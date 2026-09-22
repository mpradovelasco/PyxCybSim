# FMU provenance — Ryu2022

This payload is distributed with PyxCybSim (decision D4b). It is a compiled artifact that
embeds code from more than one source, so its provenance is recorded here rather than left to
be reconstructed from build logs.

## Artifact

| | |
|---|---|
| File | `CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod.fmu` |
| Modelica class | `CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod` |
| FMI version | 2.0, Model Exchange (`--type me`) |
| Built | 2026-09-20 |

## Source revision — the licensing condition

Author decision A2 licensed CybSim BSD-3-Clause, and made the grant **non-retroactive**: an
FMU built before the licence existed is not cleared by it. This payload was therefore
**regenerated** from the licensed revision, not carried over.

| | |
|---|---|
| Repository | `mpradovelasco/CybSim` |
| Branch | `workingMPV` |
| Commit | `4955da55448b6703d80d4014e7b0afa7ff4ee936` (`4955da5`) |
| Licence at that revision | BSD-3-Clause, Copyright (c) 2022-2026 Manuel Prado-Velasco |

Any future regeneration must use that revision or a later one carrying the same grant.

## Toolchain

| | |
|---|---|
| Compiler | OpenModelica `v1.28.0-dev.752+g997b1dbf27.cmake` |
| Compiler options applied | `-d=evaluateAllParameters` |

**Why that option is present.** Without it this compiler emits invalid C for this model —
around 900 errors, led by ~282 `unknown type name`, because record `typedef`s for derived
record types are not emitted while the functions returning them are. Controlled A/B evidence:

| Options | Result |
|---|---|
| none | fails, 900 C errors |
| `--evaluateStructuralParameters=all` | fails identically — neither sufficient nor necessary |
| `-d=evaluateAllParameters` | **succeeds** |
| both | succeeds, equivalent to the above |

So exactly one option is required. It is passed explicitly through the generic
`--omc-flag` mechanism and is not hardcoded anywhere in the export code. No model parameter,
equation, or CybSim source was changed to make the compiler succeed.

## Embedded components and their terms

| Component | Terms |
|---|---|
| CybSim Modelica model | BSD-3-Clause — Copyright (c) 2022-2026 Manuel Prado-Velasco |
| OpenModelica Run-Time System (generated C and linked runtime) | BSD New elected, from BSD New / AGPL-3 / OSMC-PL 1.8 — Copyright (c) 1998-present OSMC |
| `binaries/win64/libwinpthread-1.dll` (MinGW-w64 winpthreads) | MIT (mingw-w64 project) and BSD-3-Clause (Lockless Inc.) |

Full notices are in [`THIRD_PARTY_NOTICES.md`](../../../../THIRD_PARTY_NOTICES.md).

## Reproducing

```powershell
conda run --no-capture-output -n om_env python core/models_mo/export_fmu.py `
  --model CybSim.UseCases.Papers.PBPK.frmRyu2022.fullMod `
  --out models/models_mo/fmu/Ryu2022 --type me --version 2.0 --clean `
  --omc-flag=-d=evaluateAllParameters
```

Re-check whether the option is still needed when the compiler is upgraded: it works around a
code-generation defect, not a property of the model, so a fixed compiler should not need it.
