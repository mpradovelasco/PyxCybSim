"""Bjornsson buprenorphine population PK structural LTI model.

This module is intentionally limited to the structural model-definition layer.
It provides a linear time-invariant system in amount coordinates:

        dA/dt = K A + B u(t)

Scope and separation
--------------------
- Structural content in this file: disposition and generic absorption branches.
- External specification layers: route/dose mapping, lag windows, finite
    zero-order input windows, covariates, and population equations.

Core realization (3-state mammillary disposition)
-------------------------------------------------
States:
- Ac, A2, A3

Dynamics:
- dAc/dt = -(k10 + k12 + k13) Ac + k21 A2 + k31 A3 + u_c
- dA2/dt = k12 Ac - k21 A2
- dA3/dt = k13 Ac - k31 A3

with:
- k10 = CL / Vc
- k12 = Q2 / Vc
- k21 = Q2 / V2
- k13 = Q3 / Vc
- k31 = Q3 / V3

Extended realization (6 states, reduced default input interface)
---------------------------------------------------------------
States:
- Ac, A2, A3, Aseq, Ad1, Ad2

Default continuous input channels:
- u_c, u_seq

Notes:
- The extended state vector retains three absorption/depot states:
  Aseq, Ad1, and Ad2.
- The default continuous input interface is intentionally reduced to two
  channels: u_c and u_seq.
- u_c(t) injects directly into Ac.
- u_seq(t) injects into Aseq and represents the finite zero-order
  sequential input window used by SL and Q1W route mappings.
- Ad1 and Ad2 are direct first-order absorption depots. In the default
  interface they are loaded externally by initial conditions or state
  jumps, not by separate continuous input channels.
- Advanced users may supply a different effective input matrix through
  upper execution layers (e.g., B_override in SimSpec or through grouped
  event-based scenario compilation). This is an execution-layer override,
  not a change to the structural model.

Administration metadata fields in ``BjornssonBPNLTIParams``
------------------------------------------------------------
``F``, ``f_seq``, ``f_d1``, ``f_d2``, ``tlag_seq``, and ``D_seq`` are
inspectable administration-mapping metadata only. They do not alter K directly.
They are intended for external scenario/input construction and preset tracking.

Recommended usage patterns (mini-API)
====================================

This module provides a *structural LTI model* for buprenorphine PK with
a clean separation between:

- structural dynamics (core + extended LTI system),
- administration mapping (presets and external input construction),
- population / covariate specifications (to be implemented externally).

The intended workflow is explicitly two-step:

    (1) obtain structural parameters
    (2) apply an administration preset (if needed)
    (3) build and simulate

----------------------------------------------------------------------
1. Structural default (no administration active)
----------------------------------------------------------------------

Use this when working with intrinsic disposition properties (e.g. Vss):

    >>> p = nominal_params()
    >>> model = make_model(p)
    >>> system = model.build()
    >>> system_core = system.core()

Notes:
- Administration metadata fields are neutral:
    F = 1, f_seq = f_d1 = f_d2 = 0
- No absorption branches are effectively active
- Suitable for structural analysis and invariant metrics

----------------------------------------------------------------------
2. Apply administration presets (extended model)
----------------------------------------------------------------------

To activate a specific administration route, apply a preset:

    >>> p = with_absorption_preset(nominal_params(), "sl")
    >>> model = make_model(p)
    >>> system = model.build()   # extended realization

Available presets:
- "sl"   : sublingual (sequential + direct branch)
- "q1w"  : weekly SC (sequential + direct)
- "q4w"  : monthly SC (two parallel direct branches)

The preset updates:
- branch rate constants (ka_seq, ka_d1, ka_d2)
- administration metadata:
    F, f_seq, f_d1, f_d2, tlag_seq, D_seq

Important:
- These metadata fields DO NOT modify the structural K matrix directly
- They are intended for external input construction and bookkeeping

----------------------------------------------------------------------
3. Input construction (external responsibility)
----------------------------------------------------------------------

The LTI model defines default continuous input channels only:

    Core:
        u_c

    Extended (default):
        u_c, u_seq

Users must construct inputs externally, consistent with the preset:

Examples:

SL:
    u_c(t):   direct input component into Ac
    u_seq(t): lagged finite zero-order window into Aseq
    Ad1:      loaded via initial condition or state jump (first-order
              absorption into Ac via ka_d1)
    Ad2:      unused for this route (zero initial condition)

Q1W:
    u_c(t):   direct input component into Ac
    u_seq(t): zero-order window into Aseq (no lag)
    Ad1:      loaded via initial condition or state jump
    Ad2:      unused for this route

Q4W:
    u_c(t):   direct input component into Ac
    u_seq(t): unused for this route (zero)
    Ad1:      loaded via initial condition or state jump (fast branch)
    Ad2:      loaded via initial condition or state jump (slow branch)

Route-dependent dose splitting, lag windows, finite zero-order inputs,
dose-dependent bioavailability, covariates, and inter-individual
variability remain responsibilities of the scenario/notebook layer.

----------------------------------------------------------------------
4. Accessing core vs extended realizations
----------------------------------------------------------------------

The extended system is always built by default:

    >>> system = model.build()

To extract the structural core:

    >>> system_core = system.core()

Use:
- core → intrinsic PK properties (Vss, MRT, etc.)
- extended → route-dependent simulations and Vz estimation

----------------------------------------------------------------------
5. Population and covariates (external layer)
----------------------------------------------------------------------

This module does NOT implement:
- covariate equations
- inter-individual variability
- dose-dependent bioavailability laws

These must be applied externally (e.g. in notebooks, sweeps, or a
future population specification layer).

Typical pattern:

    >>> p0 = nominal_params()
    >>> p_i = apply_covariates_and_IIV(p0, subject_data)
    >>> p_i = with_absorption_preset(p_i, "sl")

----------------------------------------------------------------------
6. Design philosophy
----------------------------------------------------------------------

The model intentionally enforces:

    structure ⟂ administration ⟂ population

to ensure:
- reusability across studies
- clean mathematical interpretation
- compatibility with PyxCybSim sweeps and simulation engines

Do NOT:
- embed covariates in the structural builder
- encode tlag or dosing windows in K
- couple dose → bioavailability laws inside this module

These belong to higher-level specifications.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any, Dict, Literal, Optional, Tuple

import numpy as np

from core.models_py.linmodels import LinMatrices, LinModel, as_float_matrix
from core.models_py.linoperators import is_hurwitz
from core.ownSetting.units import magnitude_in, ureg


PresetName = Literal["sl", "q1w", "q4w"]


@dataclass(frozen=True)
class BjornssonBPNLTIParams:
    """Parameters for the Bjornsson buprenorphine structural LTI model.

    Nominal semantics
    -----------------
    ``nominal_params()`` returns a structural default set. It is not an active
    route-specific population specification. Administration mapping fields are
    metadata for external use and preset bookkeeping.
    """

    # Disposition (paper typical values)
    CL: Any = 52.1 * ureg.L / ureg.h
    Vc: Any = 64.3 * ureg.L
    Q2: Any = 186.0 * ureg.L / ureg.h
    V2: Any = 130.0 * ureg.L
    Q3: Any = 60.3 * ureg.L / ureg.h
    V3: Any = 1580.0 * ureg.L

    # Absorption branch first-order rates (structural branch kinetics).
    ka_seq: Any = 1.72 / ureg.h
    ka_d1: Any = 0.0875 / ureg.h
    ka_d2: Any = 0.00166 / ureg.h

    # External administration-mapping metadata (does not alter K directly).
    F: float = 1.0
    f_seq: float = 0.0
    f_d1: float = 0.0
    f_d2: float = 0.0
    tlag_seq: Any = 0.0 * ureg.h
    D_seq: Any = 0.0 * ureg.h

    # Canonical PyxCybSim units
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L

    # Naming
    state_names_core: Tuple[str, ...] = ("Ac", "A2", "A3")
    state_names_ext: Tuple[str, ...] = ("Ac", "A2", "A3", "Aseq", "Ad1", "Ad2")
    input_names_core: Tuple[str, ...] = ("u_c",)
    input_names_ext: Tuple[str, ...] = ("u_c", "u_seq")

    def n_core(self) -> int:
        return 3

    def n_ext(self) -> int:
        return 6


def nominal_params() -> BjornssonBPNLTIParams:
    """Return structural default parameters with neutral admin-mapping metadata."""
    return BjornssonBPNLTIParams()


def with_absorption_preset(
    params: BjornssonBPNLTIParams,
    preset: PresetName,
) -> BjornssonBPNLTIParams:
    """Return a parameter copy with a named administration preset.

    This helper updates branch kinetics and administration metadata for
    inspectability. Route/dose timing and finite-window input shaping remain
    external to this structural module.
    """
    p = preset.lower()
    if p == "sl":
        out = replace(
            params,
            F=0.14,
            f_seq=0.759,
            f_d1=0.241,
            f_d2=0.0,
            tlag_seq=0.171 * params.t_unit,
            D_seq=0.419 * params.t_unit,
            ka_seq=1.72 / params.t_unit,
            ka_d1=0.0875 / params.t_unit,
        )
    elif p == "q1w":
        out = replace(
            params,
            F=1.0,
            f_seq=0.455,
            f_d1=0.545,
            f_d2=0.0,
            tlag_seq=0.0 * params.t_unit,
            D_seq=10.1 * params.t_unit,
            ka_seq=0.0401 / params.t_unit,
            ka_d1=0.00565 / params.t_unit,
        )
    elif p == "q4w":
        out = replace(
            params,
            F=1.0,
            f_seq=0.0,
            f_d1=0.0863,
            f_d2=0.9137,
            tlag_seq=0.0 * params.t_unit,
            D_seq=0.0 * params.t_unit,
            ka_d1=0.0441 / params.t_unit,
            ka_d2=0.00166 / params.t_unit,
        )
    else:
        raise ValueError(f"Unknown preset {preset!r}. Use one of: 'sl', 'q1w', 'q4w'.")

    _validate_admin_mapping(out, context=f"preset={p}")
    return out


def _validate_bounded_fraction(value: float, name: str) -> None:
    if not (0.0 <= float(value) <= 1.0):
        raise ValueError(f"{name} must be within [0, 1], got {value!r}.")


def _validate_admin_mapping(params: BjornssonBPNLTIParams, *, context: str) -> None:
    _validate_bounded_fraction(params.F, "F")
    _validate_bounded_fraction(params.f_seq, "f_seq")
    _validate_bounded_fraction(params.f_d1, "f_d1")
    _validate_bounded_fraction(params.f_d2, "f_d2")

    frac_sum = float(params.f_seq + params.f_d1 + params.f_d2)
    if frac_sum > 1.0 + 1e-12:
        raise ValueError(
            f"Branch fraction sum must be <= 1 in {context}; got {frac_sum:.6g}."
        )


def _to_rate(value: Any, t_unit: Any, name: str) -> float:
    try:
        return float(value.to(1 / t_unit).magnitude)
    except Exception as exc:  # pragma: no cover - defensive path
        raise ValueError(f"Parameter {name!r} must be convertible to 1/{t_unit}.") from exc


def build_bjornsson_bpn_lti(params: BjornssonBPNLTIParams) -> LinMatrices:
    """Build Bjornsson buprenorphine LTI matrices (extended realization).

    Input semantics:
    - Core: ``u_c`` injects Ac.
    - Extended (default): ``u_c`` injects Ac; ``u_seq`` injects Aseq.
      ``Ad1`` and ``Ad2`` are direct first-order depot states retained in
      ``Kext``. In the default interface they are loaded externally by
      initial conditions or state jumps, not by separate continuous input
      channels.
    - Advanced users may supply a different effective input matrix through
      upper execution layers (e.g., ``B_override`` in ``SimSpec``). This
      is documented as an execution-layer override, not as a change to the
      default structural model.

    Administration metadata fields are validated here for basic physical ranges,
    but they do not alter K directly.
    """
    p = params
    _validate_admin_mapping(p, context="build")

    k10 = float((p.CL / p.Vc).to(1 / p.t_unit).magnitude)
    k12 = float((p.Q2 / p.Vc).to(1 / p.t_unit).magnitude)
    k21 = float((p.Q2 / p.V2).to(1 / p.t_unit).magnitude)
    k13 = float((p.Q3 / p.Vc).to(1 / p.t_unit).magnitude)
    k31 = float((p.Q3 / p.V3).to(1 / p.t_unit).magnitude)

    ka_seq = _to_rate(p.ka_seq, p.t_unit, "ka_seq")
    ka_d1 = _to_rate(p.ka_d1, p.t_unit, "ka_d1")
    ka_d2 = _to_rate(p.ka_d2, p.t_unit, "ka_d2")

    # Core mammillary 3-compartment disposition.
    Kcore = np.array(
        [
            [-(k10 + k12 + k13), k21, k31],
            [k12, -k21, 0.0],
            [k13, 0.0, -k31],
        ],
        dtype=float,
    )
    Kcore = as_float_matrix(Kcore, name="Kcore")
    if not is_hurwitz(Kcore):
        raise ValueError("Kcore is not Hurwitz (unstable LTI system).")

    Bcore = np.zeros((p.n_core(), 1), dtype=float)
    Bcore[0, 0] = 1.0
    Bcore = as_float_matrix(Bcore, name="Bcore")

    Kext = np.zeros((p.n_ext(), p.n_ext()), dtype=float)
    Kext[: p.n_core(), : p.n_core()] = Kcore

    # Absorption branches feed Ac and have first-order depletion.
    Kext[0, 3] = ka_seq
    Kext[0, 4] = ka_d1
    Kext[0, 5] = ka_d2
    Kext[3, 3] = -ka_seq
    Kext[4, 4] = -ka_d1
    Kext[5, 5] = -ka_d2

    Kext = as_float_matrix(Kext, name="Kext")
    if not is_hurwitz(Kext):
        raise ValueError("Kext is not Hurwitz (unstable LTI system).")

    Bext = np.zeros((p.n_ext(), 2), dtype=float)
    Bext[0, 0] = 1.0  # u_c -> Ac
    Bext[3, 1] = 1.0  # u_seq -> Aseq
    # Ad1 (row 4) and Ad2 (row 5) remain as states in Kext but have no
    # default continuous input channel; they are loaded externally via
    # initial conditions or state jumps at the scenario/notebook layer.
    Bext = as_float_matrix(Bext, name="Bext")

    inv_vc = 1.0 / magnitude_in(p.Vc, p.V_unit)
    Cs_core: Dict[str, np.ndarray] = {
        "Cp": np.array([[inv_vc, 0.0, 0.0]], dtype=float),
        "A_disposition": np.array([[1.0, 1.0, 1.0]], dtype=float),
        "A_total": np.array([[1.0, 1.0, 1.0]], dtype=float),
    }
    Cs_ext: Dict[str, np.ndarray] = {
        "Cp": np.array([[inv_vc, 0.0, 0.0, 0.0, 0.0, 0.0]], dtype=float),
        "A_disposition": np.array([[1.0, 1.0, 1.0, 0.0, 0.0, 0.0]], dtype=float),
        "A_total_extended": np.array([[1.0, 1.0, 1.0, 1.0, 1.0, 1.0]], dtype=float),
        "A_total": np.array([[1.0, 1.0, 1.0, 1.0, 1.0, 1.0]], dtype=float),
    }

    meta = dict(
        model="BjornssonBPNLTI",
        variant="extended",
        core=dict(
            K=Kcore,
            B=Bcore,
            Cs=Cs_core,
            state_names=p.state_names_core,
            input_names=p.input_names_core,
        ),
        Cs=Cs_ext,
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )

    return LinMatrices(K=Kext, B=Bext, meta=meta)


def make_model(params: Optional[BjornssonBPNLTIParams] = None) -> LinModel:
    """Factory returning a PyxCybSim LinModel for Bjornsson buprenorphine."""
    p = nominal_params() if params is None else params
    return LinModel(
        name="BjornssonBPNLTI",
        params=p,
        builder=build_bjornsson_bpn_lti,
        state_names=p.state_names_ext,
        input_names=p.input_names_ext,
    )


