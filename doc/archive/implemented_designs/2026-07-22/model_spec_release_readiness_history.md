# Declarative model-spec release-readiness history

Historical status: **partially implemented and superseded**  
Original review: **2026-06-05**  
Archived: **2026-07-22**

This document preserves the durable architecture and disposition of
`notes/model-spec-release-readiness-2026-06-05.md`. It is historical context,
not the current release claim. Current declarations, implementation, tests, and
agent wrappers are authoritative.

## Durable architecture

The declarative pipeline separates responsibilities as follows:

```text
.modelspec source
  -> parser and immutable IR
  -> dimensional validation
  -> numeric lowering
  -> optional generated Python model module
```

The validator owns unit compatibility without constructing runtime matrices.
Lowering owns numeric state/input ordering and the
`K[destination, origin]` convention. Generation targets the existing runtime
model contract; scenarios, datasets, metrics, and notebooks remain outside the
model declaration layer. A generated Python module is derived from its
`.modelspec` and never becomes authoritative over it.

## Disposition of the 2026-06-05 gaps

- **Runtime observables: implemented.** Linear code generation now constructs
  `Cs` mappings for supported state-linear observables and rejects affine,
  nonlinear, or unsupported expressions. The generated
  `models/models_py/two_comp_depot.py` contains `Cs_core`, `Cs_ext`, output
  names, and observable units.
- **Persisted source location: superseded.** The old
  `core/models_py/model_specs/` path no longer exists. Current authoritative
  declarations live under `models/models_py/*.modelspec`.
- **Persisted-file entry point and operating guide: implemented.** Use
  `tools/agent/generate_model_from_spec.py` and the maintained model-spec
  sections of `doc/guia_operativa_agentes_pyxcybsim.md` and
  `doc/guia_prompt_files_copilot_codex.md`.
- **Persisted-spec test coverage: present but inconsistent.** Current tests
  contain persisted-source contract and CLI cases, but at audit time
  `tests/test_modelspec_generate_cli.py` still named the removed
  `core/models_py/model_specs/` path and
  `tests/test_model_spec_consolidation_contract.py` constructed a nonexistent
  `pyxcybsim/models/models_py/` path from the repository root. This is a current
  test-maintenance gap, not evidence that the historical source path remains
  valid.

The historical focused and broad test counts apply only to the 2026-06-05
checkout. They must not be presented as current validation.

Current authoritative replacements:

- `models/models_py/*.modelspec`
- `core/models_py/specs/`
- `tools/agent/generate_model_from_spec.py`
- `scripts/modelspec_generate.py`
- current `tests/test_model_spec_*.py` and `tests/test_modelspec_generate_cli.py`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `.github/prompts/create-model-linear-spec.prompt.md`
