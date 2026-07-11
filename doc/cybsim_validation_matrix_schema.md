# CybSim Validation Matrix Schema

**Status:** Track O Phase C4 operational schema.
**Owner:** PyxCybSim `tools/agent` operational layer.
**Output boundary:** all generated reports, fingerprints, result files, and logs must stay below `notes/agent-runs/YYYY-MM-DD/<run-id>/` or another PyxCybSim path that is explicitly rejected if it resolves inside the independent CybSim repository.

This schema declares CybSim Modelica validation requests. It does not encode a terminology-migration policy and it must not be treated as a source-edit authorization for `CybSim/**/*.mo` or `package.order`.

## Matrix Document

A matrix file is UTF-8 JSON:

```json
{
  "schema_version": "cybsim-validation-matrix-v1",
  "matrix_id": "om1-pilot",
  "description": "Optional human context.",
  "entries": []
}
```

Required top-level fields:

- `schema_version`: must be `cybsim-validation-matrix-v1`.
- `matrix_id`: stable identifier for reports and baseline provenance.
- `entries`: non-empty array of validation entries.

Optional top-level fields:

- `description`: short context note.
- `metadata`: JSON object copied into reports without interpretation.

## Entry Object

Each `entries[]` object declares one class:

```json
{
  "id": "biCmpPK",
  "class": "CybSim.Test.PKmetricsOne.biCmpPK",
  "stages": ["load", "exists", "restriction", "check", "instantiate"],
  "required": true,
  "rationale": "Representative compact PBPK/PK structural carrier.",
  "expected_restriction": "model",
  "simulation": null
}
```

Required fields:

- `id`: stable unique entry identifier.
- `class`: fully qualified CybSim Modelica class path.
- `stages`: explicit list using `load`, `exists`, `restriction`, `check`, `instantiate`, and optionally `simulate`.
- `required`: boolean; required entry failures make the matrix fail.
- `rationale`: why this class is part of the matrix.

Optional fields:

- `expected_restriction`: expected Modelica restriction such as `model`, `package`, `function`, `record`, or `connector`.
- `expected_failure`: expected standalone failure classification for documented partial/outer cases.
- `metadata`: JSON object copied into the entry report.

Simulation entries must include `simulate` in `stages`, plus `load`, `exists`, and `restriction`, and must define `simulation`.

## Simulation Object

```json
{
  "start_time": 0.0,
  "stop_time": 1.0,
  "number_of_intervals": 20,
  "time_samples": [0.0, 0.5, 1.0],
  "method": "dassl",
  "use_recorded_defaults": false,
  "parameter_overrides": {},
  "start_value_overrides": {},
  "variables": [
    {
      "source": "central_amount",
      "result": "central.amount",
      "required": true,
      "unit": "mol",
      "abs_tol": 1e-9,
      "rel_tol": 1e-6
    }
  ]
}
```

Required simulation fields:

- `start_time`, `stop_time`, `number_of_intervals`: explicit OpenModelica simulation grid.
- Either `method` or `use_recorded_defaults: true`: deliberate solver policy.
- `variables`: non-empty array of exact result-variable mappings.

Optional simulation fields:

- `time_samples`: explicit sample times for fingerprints. If absent, the wrapper records the full uniform grid implied by `start_time`, `stop_time`, and `number_of_intervals`.
- `parameter_overrides`: JSON object of OpenModelica parameter overrides.
- `start_value_overrides`: JSON object of start-value overrides.

Each variable requires:

- `source`: stable matrix-facing name.
- `result`: exact Modelica result name, never guessed.
- `required`: boolean.
- `abs_tol`: finite non-negative absolute tolerance.
- `rel_tol`: finite non-negative relative tolerance.

Optional variable fields:

- `unit`: unit provenance when known.
- `description`: short context note.

Ambiguous or missing result-variable mappings are failures. The wrapper must not infer variables from display labels, source names, or partial matches.

## Fingerprint Object

Captured fingerprints are deterministic JSON objects containing:

- matrix id and entry id;
- PyxCybSim and CybSim Git identity summaries;
- CybSim source root and `package.mo`;
- OpenModelica and MSL versions when available;
- class path and structural stage results from the C3 class validator;
- simulation request, including grid, solver policy, overrides, and selected variables;
- explicit `time_samples`;
- selected variable values at those samples;
- result-file provenance;
- per-variable finite counts;
- per-variable tolerances;
- diagnostics and status.

The baseline file written by capture mode has this shape:

```json
{
  "schema_version": "cybsim-validation-fingerprint-v1",
  "matrix_id": "om1-pilot",
  "captured_at": "ISO-8601",
  "fingerprints": []
}
```

## Compare Outcomes

Compare mode requires an approved baseline path. It fails when:

- a baseline entry is missing;
- a current required entry is missing;
- time grids differ;
- a required variable is absent;
- a value is non-finite;
- `abs(current - baseline)` exceeds `abs_tol + rel_tol * abs(baseline)`.

Baseline files are never replaced silently. Capture mode refuses to overwrite an existing `--baseline-out` unless `--overwrite-baseline` is supplied.
