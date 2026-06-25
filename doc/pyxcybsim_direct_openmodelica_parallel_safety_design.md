# PyxCybSim Direct OpenModelica Parallel-Safety Design

Status: External Layer vNext Phase 3 design, Phase 4 fake-first prototype,
and Phase 11O optional real process-isolated Direct OM runtime path.

## 1. Current Context And Assumptions

The stable direct OpenModelica external layer remains explicit and sequential:

```text
OMExternalCaseSpec
  -> om_external_case_to_request(...)
  -> OMSimulationRequest
  -> run_om_external(...)
  -> ExternalSimulationOutcome
```

`run_om_external_batch(...)` preserves deterministic case order by default.
`OMExternalExecutionPolicy(max_workers=1, parallel_mode="sequential")` is the
stable default. Phase 11O adds an explicit optional
`parallel_mode="process_isolated"` path for real Direct OM runtime execution;
it does not make parallel execution automatic or default. Phase W2 also makes
explicit Modelica wrappers first-class Direct OM targets:

```text
OMExternalCaseSpec.wrapper_spec / wrapper_spec_id
  -> wrapper metadata/provenance
  -> OMSimulationRequest.model_class = simulated wrapper class
```

The proven runtime-active input trajectory path is still narrow:

```text
OMInputTrajectory
  -> modelica_text table file
  -> inputFileName / inputTableName parameter overrides
  -> CombiTimeTableSmoke.TableSignal
```

This design assumes that:

- OMPython session thread-safety is not proven;
- OpenModelica compiler/session state may be mutable and shared;
- `simulate(...)` writes result files and temporary compilation artifacts into
  the active OpenModelica working directory;
- Windows file locks can delay cleanup of result files;
- table files and wrapper package loading are runtime-active artifacts and
  must be isolated per case before concurrency is allowed.

## 2. Target Capability

Define the safe boundary for Direct OM parallel execution.

Phase 11O implements the first guarded real path:

- `parallel_mode="sequential"` remains the stable default;
- `parallel_mode="process_isolated"` is explicit opt-in;
- each concurrent case runs in a separate worker process;
- each worker creates and owns its own Direct OM backend/session;
- thread-based and shared-session Direct OM parallelism remain rejected;
- process-mode results are returned in declared case order with structured
  per-case failures.

## 3. Non-Goals

Phase 3 did not implement Direct OM parallel execution. Phase 11O still does
not implement:

- unrestricted `max_workers > 1` runtime behavior outside the explicit
  `parallel_mode="process_isolated"` contract;
- thread-based OpenModelica execution;
- shared-session concurrent OpenModelica commands;
- timeout or cancellation mechanics;
- generated Modelica wrappers;
- `.experimentspec` input-trajectory syntax;
- expression parsing, sampling, or lowering;
- FMU input trajectories or PyFMI support;
- R/PKNCA or NONMEM execution;
- internal scenario input compilation.

## 4. Affected Layers And Files

Primary layer:

- external Direct OM execution under `core/models_mo/`.

Documentation authorities:

- `doc/pyxcybsim_direct_openmodelica_execution_options_inputs_batch_design.md`;
- `doc/pyxcybsim_direct_openmodelica_input_trajectory_design.md`;
- `doc/pyxcybsim_direct_openmodelica_real_input_wrapper_design.md`;
- `doc/pyxcybsim_external_layer_vnext_roadmap.md`;
- `doc/pyxcybsim_external_layer_vnext_expression_inputs_plan.md`;
- `doc/pyxcybsim_external_layer_future_technical_debt.md`;
- `doc/pyxcybsim_external_layer_documentation_index.md`;
- `MARKED_TESTS_MANIFEST.md`.

Future implementation files, if Phase 4 is accepted:

```text
core/models_mo/om_external_runner.py
core/models_mo/om_runtime.py
core/models_mo/_om_result_files.py
core/models_mo/om_session.py
tests/test_om_external_runner.py
tests/test_om_input_trajectories.py
tests/test_om_wrapper_registry.py
```

## 5. Parallel-Safety Contract

### 5.1 Supported Baseline

The supported Direct OM batch policy remains:

```text
max_workers = 1
execution_scope = direct_om_sequential_batch
```

Sequential behavior is not a fallback failure. It is the current supported
production policy.

### 5.2 Thread Policy

Direct OM must not use thread-based parallelism for real OpenModelica
execution.

Reasons:

- OMPython session thread-safety is not established;
- concurrent `sendExpression(...)` calls could interleave;
- OpenModelica session state includes loaded classes, active directory,
  compiler state, and error strings;
- cleanup and result-file discovery depend on mutable session and filesystem
  state.

### 5.3 Process Isolation Policy

Any future true parallel prototype must use process isolation:

- one worker process per concurrent case;
- one OpenModelica session per worker process;
- no shared `OMSessionController` across workers;
- no shared `OMDirectRuntimeBackend` across workers;
- no shared current OpenModelica working directory;
- no cross-process mutation of prepared input trajectory files.

Injected fake runners may be used for sandbox concurrency tests, but fake
parallelism must not imply real OpenModelica parallel support.

### 5.4 Working Directory Policy

Every concurrently executable case must have a resolved per-case working
directory before the worker starts.

Required directory shape:

```text
<batch_working_directory_root>/
  0001_case_id/
  0002_case_id/
```

The per-case directory owns:

- generated `modelica_text` input trajectory table files;
- any case-local copied or generated artifact files, if a later phase allows
  them;
- OpenModelica result files such as `<result_prefix>_res.mat`;
- OpenModelica logs or captured command transcripts, if implemented;
- case-local cleanup diagnostics.

Caller-supplied per-case directories are allowed only when each case resolves
to a distinct absolute directory. A future Phase 4 prototype must reject
duplicate resolved directories.

### 5.5 Result File Policy

Every case must have a deterministic unique result prefix within its working
directory:

```text
0001_case_id
0002_case_id
```

If a caller supplies `result_file_stem`, Phase 4 must validate uniqueness
within the resolved per-case directory. Duplicate stems are acceptable only
when the directories differ.

`_om_result_files.py` remains the authority for result-file normalization and
cleanup provenance. Phase 4 should not bypass it.

### 5.6 Runtime-Active Table Artifact Policy

Input trajectory files are runtime-active when:

```text
input_trajectory_table_format = "modelica_text"
wrapper_spec.binding_kind = "explicit_table_file_wrapper"
```

For concurrency, each case must write its own table file under its own
working directory. Table paths passed through `inputFileName` must be absolute
or normalized paths with Windows-safe separators, as provided by the existing
parameter-override builder.

Shared caller-owned table files are out of scope for the first parallel
prototype. They need an explicit read-only ownership contract before use.

### 5.7 Wrapper Binding Policy

Phase W2 wrapper binding remains mandatory for table-file trajectories.

Parallel execution must preserve:

- `wrapper_spec_id`;
- original model class;
- simulated wrapper class;
- wrapper source path;
- target input;
- file/table parameter names;
- table source type;
- interpolation/extrapolation;
- result mappings.

Wrapper source packages under `core/models_mo/wrappers/...` are read-only
source. They may be loaded by each worker session, but they must not be copied
or modified unless a later wrapper artifact policy explicitly allows it.

### 5.8 Session And Package Loading Policy

Each real OpenModelica worker must:

- create its own OMPython/OpenModelica session;
- load Modelica Standard Library as needed;
- load CybSim only when requested;
- load explicit wrapper packages before simulating wrapper classes, if Phase 4
  adds explicit wrapper package loading to the runtime path;
- close or quit its session best-effort after completion.

Shared preload caches are out of scope for the first prototype.

### 5.9 Timeout And Cancellation Policy

Phase 3 does not implement timeout enforcement. Phase 4 may add a design-local
prototype only if it uses process boundaries:

- worker process timeout can terminate the worker process;
- timeout diagnostics must preserve case id, worker id, model class, wrapper
  metadata, working directory, and any partial logs;
- timeout cleanup is best-effort and must not delete caller-owned directories.

Thread cancellation is out of scope.

### 5.10 Cleanup Policy

Cleanup remains best-effort:

- caller-owned directories are preserved;
- runtime-owned temporary directories may be deleted after successful result
  extraction;
- Windows lock failures remain warnings with preserved paths;
- cleanup failure must not convert a successful simulation into a failed case;
- cleanup diagnostics must include owner, attempted status, result file, and
  Windows lock classification when available.

## 6. Diagnostics Contract

Future parallel diagnostics must distinguish:

- unsupported `max_workers > 1` when parallel execution is disabled;
- duplicate case ids;
- duplicate resolved working directories;
- duplicate result stems inside one directory;
- input trajectory table write failures;
- wrapper binding failures;
- wrapper package load failures;
- OpenModelica session creation failures;
- class existence failures;
- simulation failures;
- output extraction failures;
- timeout/cancellation failures;
- result-file discovery failures;
- cleanup warnings and cleanup failures.

Every diagnostic should include:

- case id and case index;
- batch id when present;
- execution mode: sequential, fake-parallel, or process-isolated;
- worker id or process id when available;
- model class actually simulated;
- original model class and wrapper class when a wrapper is involved;
- working directory and result prefix;
- generated input table paths and table names when present;
- preserved OpenModelica command text or normalized request fields.

## 7. Fake-Test Strategy For Phase 4

Phase 4 should stay fake-first. Sandbox tests should not require
OpenModelica.

Required fake tests:

- `max_workers=1` retains existing sequential behavior;
- unsupported parallel mode remains rejected when not explicitly enabled;
- accepted experimental process-parallel policy requires per-case working
  directories;
- duplicate resolved working directories are rejected;
- result prefixes are unique within each resolved directory;
- modelica_text table files are written under per-case directories;
- wrapper-bound requests preserve W2 metadata/provenance;
- fake worker results preserve declared case order when requested;
- failure isolation works when one fake worker fails;
- fail-fast semantics are deterministic;
- cleanup warnings remain non-fatal;
- no shared backend/session object is passed into worker processes;
- diagnostics include case id, worker mode, directory, result prefix, and
  wrapper metadata where applicable.

## 8. Optional Real-OM Smoke Strategy

Real OpenModelica parallel smoke must be optional and marked `modelica` and
`integration`.

Phase 11O implements the first real smoke:

- use the tiny `CombiTimeTableSmoke.TableSignal` wrapper;
- run two short cases in isolated worker processes;
- use separate per-case working directories and generated `modelica_text`
  tables;
- verify each case produces output and output changes according to its table;
- preserve logs and result-file provenance;
- skip clearly when OMPython/OpenModelica is unavailable.

Do not use CybSim `biCmpPK` as the first parallel smoke. It is useful scalar
override coverage but slower, model-specific, and not a table-consumption
parallel-safety proof.

## 9. Relationship To Expression Inputs

Expression inputs remain deferred.

Phase 3 matters for expression-input work because W3/X6 will eventually
materialize expression-generated tables and bind them to explicit wrappers. If
those cases run in batches, every expression table artifact must be isolated
under the same per-case directory and provenance rules defined here.

No `VERSION: 1.2`, `EXTERNAL_INPUT_TRAJECTORIES`, `EXTERNAL_INPUTS`, or
`DYNAMIC_INPUT` syntax is added in Phase 3.

## 10. Risks And Mitigations

| Risk | Mitigation |
| --- | --- |
| Shared OpenModelica state corrupts concurrent runs | Use process-isolated sessions only; reject thread/shared-session parallelism. |
| Result files collide | Require per-case directories and unique result prefixes. |
| Generated table files collide or are overwritten | Write one table per case under the case working directory; reject duplicate path resolution. |
| Windows file locks break cleanup | Preserve caller-owned directories and report best-effort cleanup warnings. |
| Fake tests overclaim real OM safety | Classify fake parallel tests as request/artifact isolation only; keep real smoke optional and marked. |
| Wrapper metadata is lost in worker boundaries | Serialize wrapper metadata into request provenance before dispatch. |
| Future expression input work bypasses wrapper checks | Keep W2 wrapper binding mandatory for table-file trajectories. |

## 11. Recommended Phase 4 Scope

Recommended next phase:

```text
External Layer vNext Phase 4 - Direct OM Parallel-Safety Prototype
```

Phase 4 should implement only the conservative prototype accepted here:

- fake-first process-isolation contract tests;
- no thread-based real OpenModelica execution;
- no shared session parallelism;
- no public claim that real OpenModelica parallel execution is supported unless
  an optional marked real smoke passes;
- preserve sequential execution as the stable default;
- keep `.experimentspec` and expression-input parser work deferred.

Acceptance criteria for Phase 4:

- existing sequential batch behavior remains unchanged for `max_workers=1`;
- any experimental parallel mode is explicit and process-isolated;
- per-case directories, result prefixes, table artifacts, wrapper provenance,
  and cleanup diagnostics are validated in sandbox fake tests;
- optional real OpenModelica smoke passes or skips cleanly;
- no internal scenario input compilation, PyFMI, FMU trajectories, R/PKNCA,
  NONMEM, generated wrappers, or `.experimentspec` syntax is added.

## 12. Phase 4 Prototype Result

Phase 4 implemented the conservative fake-first subset:

- `OMExternalExecutionPolicy.parallel_mode` keeps `sequential` as the stable
  default;
- `parallel_mode="process_isolated_prototype"` is opt-in and validation-only;
- `max_workers > 1` remains rejected for stable sequential execution;
- process-isolated prototype dispatch raises before OpenModelica is run;
- injected shared `OMDirectRuntimeBackend` objects are rejected in prototype
  mode;
- `validate_om_external_parallel_safety(...)` reports duplicate resolved
  working directories, duplicate result prefixes inside one working directory,
  and input-trajectory cases without deterministic table ownership;
- normal sandbox tests use fake runners only;
- no thread-based, shared-session, or real process-parallel OpenModelica
  execution is implemented or claimed.

Recommended next phase:

```text
External Layer vNext Phase X1 - External Expression Inputs Design Contract
```

Rationale: the Direct OM wrapper/table and artifact-isolation contracts are now
clear enough for a design-only expression-input contract. Parser/runtime work
should still wait until X1 records the VERSION: 1.2 source, validation,
lowering, wrapper-binding, diagnostics, provenance, and testing contracts.

## 13. Phase 11O Runtime Result

Phase 11O implements the optional real process-isolated runtime path:

- `OMExternalExecutionPolicy.parallel_mode` now accepts
  `process_isolated` in addition to the stable `sequential` default and the
  historical validation-only `process_isolated_prototype`;
- sequential batches still reject `max_workers > 1` and keep their existing
  execution scope/provenance;
- process-isolated batches reject `runner=` and shared
  `OMDirectRuntimeBackend` objects because those are in-process/shared-session
  hooks;
- process-isolated batches use `ProcessPoolExecutor`, request payload
  serialization, one backend/session per worker process, deterministic
  declared-case output ordering, and structured partial failures;
- process-mode provenance records `process_worker_mode`,
  `real_parallel_openmodelica_execution`, `worker_pid`,
  `request_provenance`, and explicit `thread_parallel_execution=False` and
  `shared_om_session_parallel_execution=False`;
- sandbox tests use a picklable process-runner hook to prove process-boundary
  ordering and partial failures without requiring OpenModelica;
- `tests/test_om_external_runner_process_isolated_real_smoke.py` is optional,
  marked `integration` and `modelica`, preflighted, and proves the tiny
  `CombiTimeTableSmoke.TableSignal` wrapper path with per-case table files and
  separate worker-owned Direct OM sessions when OpenModelica/OMPython are
  available.

Phase 11O does not add `.experimentspec` syntax, does not make OpenModelica
mandatory for sandbox validation, does not change FMU/R/PKNCA/NONMEM behavior,
and does not make Direct OM parallel execution the default.

Recommended next phase:

```text
External Layer vNext Phase 12 - CybSim/OpenModelica Model Knowledge Design
```
