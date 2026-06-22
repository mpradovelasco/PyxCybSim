# PyxCybSim External Layer Future Technical Debt

Status: current future-version debt register after Phase 31.

This document records external-layer work that remains intentionally deferred.
None of the items below were implemented in Phase 31. The current book
documentation can proceed with these limitations because they are explicit,
tested guardrails rather than hidden behavior.

## Debt Register

| Debt item | Current status | Why deferred | Blocking for current book docs? | Likely future phase/version | Technical risks | Suggested validation strategy |
| --- | --- | --- | --- | --- | --- | --- |
| Direct OM input trajectories | Not implemented. Direct OM supports parameter and start-value overrides only. | Time-varying inputs are Modelica-model specific and may require wrappers, files, or source components. | No. Document as unsupported. | Phase 30B or later direct OM input design. | Silent interpolation, unit, event, or ZOH semantic changes. | Design tests first; fake adapter tests for rejection/acceptance; optional marked real OM smoke with a simple input model. |
| External input tables | Not implemented. | Needs path ownership, cleanup, unit policy, interpolation policy, and provenance. | No. Document as unsupported. | Same design family as Phase 30B. | Caller-owned file deletion, stale file references, inconsistent table schemas. | File-ownership tests, cleanup diagnostics, Windows lock tests, schema validation tests. |
| `CombiTimeTable` workflows | Not implemented. | Requires explicit Modelica wrapper or component contract and interpolation/event semantics. | No. Document as unsupported. | Future direct OM input table phase. | Hidden Modelica structural assumptions and discontinuity behavior. | Golden Modelica examples with fake-first lowering tests and marked real OM smoke. |
| Direct OM parallel execution | Not implemented. Phase 30A direct OM batch is sequential only. | OMPython/OpenModelica session and result-file safety are not proven for concurrent execution. | No. Sequential batch is enough for current docs. | Future direct OM parallel-safety phase. | Session races, result-file collisions, compiler state mutation, Windows cleanup locks. | Process-isolated fake tests, unique working-directory tests, optional marked multi-session real OM smoke. |
| Timeout enforcement around real OM sessions | Not hardened. Phase 30A records policy shape but does not provide robust real-session enforcement. | OMPython/session cancellation behavior is fragile and platform dependent. | No. Current docs can describe timeout as future hardening. | Phase 30R or future operations hardening. | Hung external processes, orphaned sessions, partial result corruption. | Fake timeout tests, subprocess/session lifecycle tests, optional marked real timeout smoke. |
| Real stochastic execution | Not implemented. Population work is materialization only. | Execution orchestration needs explicit backend lowering, batching policy, and failure semantics. | No. Materialization-only scope is documented. | Future external population execution phase. | Seed drift, mixed backend semantics, partial failure reporting. | Deterministic materialization tests, fake execution batches, reproducibility tests across platforms. |
| R/PKNCA execution | Not implemented. Export support is table-only. | Requires R session lifecycle, package availability, result schema, and error mapping. | No. Table-only docs are sufficient. | Future PKNCA execution integration phase. | Environment coupling, package version drift, runtime failures, statistical output interpretation. | Optional marked R smoke, fixture-based output parsing, no-R default tests. |
| NONMEM execution/control stream/result parsing | Not implemented. Export support is table-only dataset generation. | Requires control-stream design, executable discovery, licensing/environment assumptions, and output parsing. | No. Table-only scope is clear. | Future NONMEM integration phase. | License-dependent failures, unsafe command execution, brittle output parsing. | Fixture-only parser tests first, optional marked NONMEM smoke, strict command construction review. |
| Broader orchestration/export hardening | Partially implemented through explicit external APIs and table writers; broader orchestration remains deferred. | Cross-backend orchestration needs more policy decisions than a single tutorial/book phase should make. | No. Current docs describe explicit per-feature APIs. | Future external workflow hardening phase. | Ambiguous ownership, inconsistent diagnostics, export collision policy. | End-to-end fake workflow tests, artifact manifest golden tests, collision-policy tests. |
| Optional real backend smoke coverage | Deferred except existing guarded paths. Normal tests are fake-first. | Real FMU/OpenModelica resources are environment dependent and should not fail ordinary CI. | No. Fake-first coverage is enough for current book docs. | Future marked smoke coverage phase. | False negatives in CI, slow tests, platform-specific failures. | Strict markers, availability probes, skip diagnostics, short scalar smoke cases. |
| Export hardening | Table-only export code exists, but advanced policies remain deferred. | Unit policies, missing data, multi-analyte conventions, BLQ/BLOQ, and collision rules need focused validation. | No. Current docs describe the conservative subset. | Phase 26R or future export hardening. | Scientific mislabeling, invalid NONMEM rows, incompatible PKNCA columns. | Schema tests, unit diagnostics tests, golden PKNCA/NONMEM table fixtures. |
| Future `.experimentspec` expansion beyond VERSION 1.1 subset | Not implemented. Current support is `EXTERNAL_MODEL`, `EXTERNAL_RUNTIME`, `EXTERNAL_VARIABLES`, `EXTERNAL_DOSE_SOURCES`, and `EXTERNAL_EXPORTS`. | Additional syntax should follow implemented runtime semantics rather than anticipate them. | No. Current subset is tutorial-ready and documented. | Future external `.experimentspec` expansion phase. | Silent conversion to internal scenario semantics, grammar drift, unsupported backend assumptions. | Parser/validator/lowering tests for each new block, explicit non-conversion tests, fake-first execution tests. |

## Blocking Assessment for Phase 31

Blocking debt before the recommended next phase: none.

The remaining items are non-blocking for book documentation because the book
integration document describes implemented behavior and names these limitations
explicitly. The final external-layer audit can proceed without implementing
future-version runtime features.

