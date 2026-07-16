# CybSim validation campaign schema

Status: `CURRENT_IMPLEMENTATION`

The campaign runner coordinates existing CybSim validators without importing
OpenModelica at module import time and without accepting arbitrary commands. It
is intended for recovery campaigns that must continue independent evidence
collection after a local failure while still requiring every required gate to
pass before the campaign can pass.

## Command

Run from the PyxCybSim repository root:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_campaign.py `
  --campaign path/to/campaign.json `
  --cybsim-root path/to/CybSim `
  --run-id phase8r2i
```

`--json-out` may select the campaign report path. Campaign reports, logs, worker
reports, work directories, and matrix baseline outputs must remain outside the
independent CybSim Git root.

## Input envelope

The input schema is `cybsim-validation-campaign-v1`.

```json
{
  "schema_version": "cybsim-validation-campaign-v1",
  "campaign_id": "phase8r2i-example",
  "description": "Illustrative typed recovery campaign.",
  "live_source": {
    "root": "C:/work/CybSim",
    "branch": "workingMPV",
    "head": "0123456789abcdef0123456789abcdef01234567"
  },
  "policies": {
    "continue_independent_validation": true,
    "phase_success_requires_all_required_gates": true
  },
  "gates": [
    {
      "gate_id": "frame_manifest",
      "evidence_domain": "frame_static",
      "worker": "frame_manifest",
      "required": true,
      "independent": true,
      "depends_on": [],
      "request": {
        "manifest": "CybSim_book/source_audit/frame_inventory.json",
        "timeout_seconds": 120
      },
      "expected_outcome": {
        "statuses": ["PASS"],
        "exit_codes": [0]
      },
      "frame_nodes": [
        "CybSim.Test.RyuPBPKframe"
      ],
      "provenance": {
        "mode": "current",
        "cybsim_head": "0123456789abcdef0123456789abcdef01234567"
      }
    },
    {
      "gate_id": "historical_note",
      "evidence_domain": "documentary_note",
      "worker": "documentary_import",
      "required": false,
      "independent": true,
      "depends_on": [],
      "request": {
        "source": "notes/agent-runs/accepted-historical-note.json"
      },
      "expected_outcome": {
        "statuses": ["PASS"],
        "exit_codes": [0]
      },
      "frame_nodes": [
        "CybSim.Test.RyuPBPKframe"
      ],
      "provenance": {
        "mode": "historical",
        "cybsim_head": "fedcba9876543210fedcba9876543210fedcba98",
        "source": "Accepted evidence captured at the historical commit."
      }
    },
    {
      "gate_id": "author_gui_review",
      "evidence_domain": "manual_author_review",
      "worker": "manual_import",
      "required": true,
      "independent": false,
      "depends_on": ["frame_manifest"],
      "request": {
        "source": "notes/agent-runs/gui-review.md",
        "status": "REQUIRES_AUTHOR_GUI_REVIEW",
        "exit_code": 0,
        "git": {
          "cybsim": {
            "head": "0123456789abcdef0123456789abcdef01234567"
          }
        },
        "evidence_label": "REQUIRES_AUTHOR_GUI_REVIEW"
      },
      "expected_outcome": {
        "statuses": ["REQUIRES_AUTHOR_GUI_REVIEW"],
        "exit_codes": [0]
      },
      "frame_nodes": [
        "CybSim.Test.RyuPBPKframe.mydeskPop"
      ],
      "provenance": {
        "mode": "current",
        "cybsim_head": "0123456789abcdef0123456789abcdef01234567"
      }
    }
  ],
  "metadata": {
    "phase": "8R2I"
  }
}
```

The example intentionally does not pass until the required GUI gate is imported
as `PASS` after author review. Listing an expected non-pass outcome records the
expected classification; it does not weaken strict aggregation.

### Top-level fields

| Field | Contract |
| --- | --- |
| `schema_version` | Must be exactly `cybsim-validation-campaign-v1`. |
| `campaign_id` | Non-empty stable identifier used as the default run ID. |
| `live_source` | Exact current CybSim `root`, `branch`, and committed `head`. |
| `policies` | Both fixed policy flags must be present and `true`. |
| `gates` | Non-empty ordered array with at least one required gate. |
| `description` | Optional non-empty text. |
| `metadata` | Optional uninterpreted JSON object. |

Unknown top-level and gate fields are rejected. Gate order is preserved in the
report and human log.

## Gate contract

Every gate declares:

- a unique `gate_id`;
- one supported `evidence_domain`;
- one whitelisted `worker`;
- `required`;
- `independent`;
- an explicit ordered `depends_on` list;
- a typed `request`;
- a typed `expected_outcome`;
- zero or more fully qualified `frame_nodes`;
- current or historical `provenance`.

An independent gate must have no dependencies. A dependent gate must reference
one or more earlier gates. Only those explicit dependencies can block it. An
unrelated later gate still runs after any previous failure.

### Evidence domains and workers

| Worker | Allowed evidence domains | Execution |
| --- | --- | --- |
| `frame_manifest` | `frame_static` | Fixed call to `cybsim_validate_frame_manifest.py`. |
| `env` | `source_provenance`, `runtime` | Fixed call to `cybsim_env_check.py`. |
| `source_context` | `source_provenance` | Fixed call to `cybsim_sources_context_check.py`. |
| `class` | `class_package_structural`, `runtime` | Fixed call to `cybsim_validate_class.py`. |
| `package` | `class_package_structural` | Fixed call to `cybsim_validate_package.py`. |
| `matrix` | `class_package_structural`, `runtime`, `fingerprint` | Fixed call to `cybsim_validate_matrix.py`. |
| `documentary_import` | `documentary_note`, `source_provenance` | Imports an existing JSON or typed documentary declaration. |
| `manual_import` | `gui`, `manual_author_review` | Imports existing manual-review evidence. |

The runner constructs argument arrays for these workers and invokes them with
`shell=False`. Request fields named `command`, `argv`, `executable`, `script`,
`shell`, or `shell_command` are rejected.

### Typed worker requests

All requests may include a positive `timeout_seconds`.

| Worker | Request fields |
| --- | --- |
| `frame_manifest` | Required `manifest`. |
| `env` | Optional `load_package`, `load_msl`. |
| `source_context` | Optional `bundle_dir`, `manifest`, `require_current`; `build_if_missing` may be omitted or `false`, but `true` is rejected because source bundles are read-only campaign inputs. |
| `class` | Required `class`; optional `stages`, `simulate`, `method`; a simulation also requires `start_time`, `stop_time`, `number_of_intervals`, and non-empty `variables`. |
| `package` | Required `package`; optional `stages`, `include_partials`, `max_classes`, `roots`, `time_limit_seconds`. |
| `matrix` | Required `matrix` and `mode`; mode is `validate`, `capture`, or `compare`; optional `baseline`, `baseline_out`, `overwrite_baseline`. |
| Imports | Required `source`; optional `status`, `exit_code`, `json_report`, `log`, `artifacts`, `git`, `diagnostics`, `evidence_label`. |

Import declarations supplement Markdown or other non-JSON evidence. When the
source is an operational JSON report, its values are authoritative. A declared
status, exit code, or Git identity that contradicts the JSON report is a
contract error and the gate fails.

## Expected outcomes and strict aggregation

`expected_outcome.statuses` is a non-empty list. Optional `exit_codes` narrows
the accepted worker exit codes. Matrix gates may additionally define:

```json
{
  "statuses": ["PASS"],
  "exit_codes": [0],
  "matrix_entries": {
    "partial_outer_context": ["FAIL", "SOURCE_ERROR"]
  }
}
```

Per-entry expectations are the typed replacement for the legacy matrix
`expected_failure` annotation. They record and check the expected entry result;
the legacy annotation itself remains inert.

A gate normalizes to campaign `PASS` only when all of the following hold:

1. the worker or imported evidence reports raw `PASS`;
2. an executed worker process exits with `0` and does not time out;
3. the worker JSON report contains the same exit code as the process;
4. its typed expectation matches the process exit code;
5. its Git provenance matches;
6. no campaign preflight, worker-report, or import-contract error exists.

Thus `SKIP_UNAVAILABLE`, `PENDING`, `NO_EVIDENCE`, and
`REQUIRES_AUTHOR_GUI_REVIEW` remain explicit non-pass gate states even when
expected. A campaign passes only when the current live-source identity matches
and every required gate normalizes to `PASS`. Optional failures remain visible
but do not fail the aggregate.

A JSON report claiming `PASS` never overrides a non-zero worker process exit or
a timeout. Process exit, report exit, and timeout state are retained
separately. A mismatch between process and report exit codes is gate-fatal.

## Current and historical provenance

Every gate declares:

```json
{
  "mode": "current",
  "cybsim_head": "<commit>"
}
```

For `current`, the declared gate HEAD must equal the campaign live-source HEAD,
and the campaign root, branch, and HEAD must equal the repository identity at
execution time. The worker report must record the same `git.cybsim.head`.

For `historical`, the gate may declare an older committed HEAD. Its imported or
worker report must record that historical HEAD, while the campaign itself still
records and verifies the current live-source identity. Historical evidence is
therefore not silently promoted to current evidence.

## Recovery-matrix preflight

Before a matrix worker runs, the campaign runner diagnoses assumptions that the
current matrix worker parses but does not safely operationalize for recovery
acceptance:

- `expected_failure` without a matching typed
  `expected_outcome.matrix_entries` declaration is rejected;
- a covered `expected_failure` produces a warning that the legacy field is
  inert and the typed campaign expectation is authoritative;
- non-empty `parameter_overrides` or `start_value_overrides` are rejected;
- simulation variables with `required: false` are rejected;
- typed expectations for absent matrix entry IDs are rejected;
- baseline provenance must include `git.cybsim.head` matching the gate;
- `baseline_out` must be outside the CybSim repository.

These are local gate failures. Independent later gates continue.

## Report contract

The JSON output keeps the common `cybsim-operational-report-v1` envelope. Its
`campaign_validation` payload uses
`cybsim-validation-campaign-report-v1` and records:

- the normalized input campaign;
- declared and actual live-source identities;
- every gate in input order;
- dependency decisions;
- fixed worker command or import source;
- raw and normalized status;
- campaign exit code, worker-process exit code, worker-report exit code, and
  timeout state;
- worker JSON report and human-log paths;
- artifacts, Git identities, diagnostics, nested worker commands, stdout,
  stderr, and timeout state;
- expectation and provenance evaluations;
- strict aggregate summary and every unsatisfied required gate.

JSON keys are emitted deterministically with sorted-key serialization. The
human log preserves campaign gate order and summarizes each dependency
decision, command/import, report, log, and diagnostic.

For every executed gate, the campaign assigns one fixed
`gates/<ordered-gate>/worker_report.json` path below the campaign run directory.
Before launch it removes only a previous regular file or symlink at that exact
campaign-owned path. Symlinked run/gates/gate directories and non-file report
paths are rejected. The worker must create a fresh report at the assigned path;
an alternate path printed on stdout is not accepted. This prevents repeated
run IDs from reusing a stale worker report.
