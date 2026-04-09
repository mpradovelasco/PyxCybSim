"""
Generic mammillary LTI model template for PKMetrics.

This template targets single-compound mammillary systems in amount coordinates:

    dA/dt = K A + B u(t)

with one central compartment and any number of peripheral compartments.
The "extended" realization is deliberately generic: it may add
- a depot state,
- one or more additional peripheral compartments,
- or both.

Use this template when the target model is still clearly mammillary
(no peripheral-peripheral transfers), but the extension is not limited
to a simple depot.

Conventions preserved from PKMetrics
------------------------------------
- model-specific logic stays in this file,
- the reusable LTI infrastructure lives in ``pkmetrics.models_py.linmodels``,
- builders return plain float matrices,
- metadata carry units, names, and optional observables,
- core/extended realizations follow the schema expected by ``LinSystem.core()``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Final, Optional, Sequence, Tuple

import numpy as np

from pkmetrics.ownSetting.units import magnitude_in, ureg
from pkmetrics.models_py.linoperators import is_hurwitz
from pkmetrics.models_py.linmodels import LinMatrices, LinModel, as_float_matrix


class _UnsetType:
    """Sentinel used to mark parameters intentionally left undefined."""

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return "UNSET"


UNSET: Final = _UnsetType()


def _require_defined(value: Any, name: str) -> Any:
    """Return ``value`` or raise a clear error when it is still undefined."""
    if value is UNSET or value is None:
        raise ValueError(
            f"Parameter {name!r} is undefined. Replace UNSET with a concrete value "
            "before building the model."
        )
    return value


def _as_tuple(values: Sequence[Any], *, name: str, expected_len: int) -> Tuple[Any, ...]:
    """Validate a sequence length and return it as a tuple."""
    out = tuple(values)
    if len(out) != expected_len:
        raise ValueError(
            f"{name} must have length {expected_len}, got {len(out)}."
        )
    return out


def _to_rate(value: Any, *, name: str, t_unit: Any) -> float:
    """Convert a rate-like parameter to float in ``1 / t_unit``."""
    val = _require_defined(value, name)
    return float(val.to(1 / t_unit).magnitude)


@dataclass(frozen=True)
class MammillaryLTIParams:
    """Template parameters for a mammillary single-compound LTI model.

    Core structure
    --------------
    - state 0: central compartment
    - states 1..n: peripheral compartments

    Parameters are specified mainly as first-order rate constants. This keeps
    the template close to the LTI matrix structure while remaining easy to edit.

    Undefined parameters
    --------------------
    Required fields default to ``UNSET``. This is intentional: it forces the
    user (or Copilot) to provide concrete values instead of silently relying on
    arbitrary placeholders.
    """

    # --- Core mammillary structure ---
    peripheral_names: Tuple[str, ...] = ("P1", "P2")

    k_elim_c: Any = UNSET
    k_c_to_p: Tuple[Any, ...] = (UNSET, UNSET)
    k_p_to_c: Tuple[Any, ...] = (UNSET, UNSET)
    k_elim_p: Tuple[Any, ...] = (0.0 / ureg.h, 0.0 / ureg.h)

    # Optional volumes for observables only (the matrix builder uses rates).
    Vc: Any = UNSET
    V_peripheral: Tuple[Any, ...] = (UNSET, UNSET)

    # --- Optional extension by additional peripheral compartments ---
    extra_peripheral_names: Tuple[str, ...] = ()
    k_c_to_p_extra: Tuple[Any, ...] = ()
    k_p_to_c_extra: Tuple[Any, ...] = ()
    k_elim_p_extra: Tuple[Any, ...] = ()
    V_peripheral_extra: Tuple[Any, ...] = ()

    # --- Optional depot extension ---
    include_depot_in_extension: bool = True
    ka: Any = UNSET
    F: float = 1.0  # ka1 = F*ka ; ka0 = ka - ka1

    # --- Canonical units used by PKMetrics ---
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L

    # --- Friendly labels ---
    central_name: str = "Central"
    depot_name: str = "Depot"

    def n_core(self) -> int:
        return 1 + len(self.peripheral_names)

    def n_ext(self) -> int:
        n = 1 + len(self.peripheral_names) + len(self.extra_peripheral_names)
        if self.include_depot_in_extension:
            n += 1
        return n

    def state_names_core(self) -> Tuple[str, ...]:
        return (self.central_name, *self.peripheral_names)

    def state_names_ext(self) -> Tuple[str, ...]:
        names = [self.central_name, *self.peripheral_names, *self.extra_peripheral_names]
        if self.include_depot_in_extension:
            names.append(self.depot_name)
        return tuple(names)

    def input_names_core(self) -> Tuple[str, ...]:
        return ("u_central",)

    def input_names_ext(self) -> Tuple[str, ...]:
        if self.include_depot_in_extension:
            return ("u_depot",)
        return ("u_central",)

    def ka1(self):
        ka = _require_defined(self.ka, "ka")
        return (self.F * ka).to(1 / self.t_unit)

    def ka0(self):
        ka = _require_defined(self.ka, "ka")
        return (ka - (self.F * ka)).to(1 / self.t_unit)


def nominal_params() -> MammillaryLTIParams:
    """Return a fresh nominal parameter object."""
    return MammillaryLTIParams()


def _validate_core_lengths(p: MammillaryLTIParams) -> None:
    n_per = len(p.peripheral_names)
    _as_tuple(p.k_c_to_p, name="k_c_to_p", expected_len=n_per)
    _as_tuple(p.k_p_to_c, name="k_p_to_c", expected_len=n_per)
    _as_tuple(p.k_elim_p, name="k_elim_p", expected_len=n_per)

    n_extra = len(p.extra_peripheral_names)
    _as_tuple(p.k_c_to_p_extra, name="k_c_to_p_extra", expected_len=n_extra)
    _as_tuple(p.k_p_to_c_extra, name="k_p_to_c_extra", expected_len=n_extra)
    _as_tuple(p.k_elim_p_extra, name="k_elim_p_extra", expected_len=n_extra)

    if len(tuple(p.V_peripheral)) not in (0, n_per):
        raise ValueError(
            "V_peripheral must be empty or have the same length as peripheral_names."
        )
    if len(tuple(p.V_peripheral_extra)) not in (0, n_extra):
        raise ValueError(
            "V_peripheral_extra must be empty or have the same length as extra_peripheral_names."
        )


def _build_mammillary_K(
    *,
    t_unit: Any,
    k_elim_c: Any,
    k_c_to_p: Sequence[Any],
    k_p_to_c: Sequence[Any],
    k_elim_p: Sequence[Any],
) -> np.ndarray:
    """Build the mammillary ``K`` matrix in float magnitude form."""
    n_per = len(tuple(k_c_to_p))
    K = np.zeros((1 + n_per, 1 + n_per), dtype=float)

    kel_c = _to_rate(k_elim_c, name="k_elim_c", t_unit=t_unit)
    K[0, 0] -= kel_c

    for i, (kcp_i, kpc_i, kep_i) in enumerate(zip(k_c_to_p, k_p_to_c, k_elim_p, strict=True), start=1):
        kcp = _to_rate(kcp_i, name=f"k_c_to_p[{i-1}]", t_unit=t_unit)
        kpc = _to_rate(kpc_i, name=f"k_p_to_c[{i-1}]", t_unit=t_unit)
        kep = _to_rate(kep_i, name=f"k_elim_p[{i-1}]", t_unit=t_unit)

        # Column = origin, row = destination
        K[0, 0] -= kcp
        K[i, 0] += kcp

        K[0, i] += kpc
        K[i, i] -= (kpc + kep)

    return as_float_matrix(K, name="K")


def _build_concentration_observers(
    *,
    state_names: Sequence[str],
    central_name: str,
    Vc: Any,
    V_peripheral_all: Sequence[Any],
    V_unit: Any,
) -> Dict[str, np.ndarray]:
    """Create optional concentration observers when volumes are defined."""
    Cs: Dict[str, np.ndarray] = {}
    n = len(tuple(state_names))
    row_total = np.ones((1, n), dtype=float)

    if Vc not in (UNSET, None):
        inv_vc = 1.0 / magnitude_in(Vc, V_unit)
        row = np.zeros((1, n), dtype=float)
        row[0, 0] = inv_vc
        Cs[f"C_{central_name.lower()}"] = row

    for i, (name, vol) in enumerate(zip(state_names[1:], V_peripheral_all, strict=False), start=1):
        if vol in (UNSET, None):
            continue
        inv_v = 1.0 / magnitude_in(vol, V_unit)
        row = np.zeros((1, n), dtype=float)
        row[0, i] = inv_v
        Cs[f"C_{name.lower()}"] = row

    Cs["A_total"] = row_total
    return Cs


def build_matrices(p: MammillaryLTIParams) -> LinMatrices:
    """Build continuous-time matrices for the mammillary template.

    Notes
    -----
    - ``Kcore`` is always mammillary.
    - ``Kext`` can add extra mammillary states and/or a depot.
    - Both realizations are checked with ``is_hurwitz``.
    """
    _validate_core_lengths(p)

    k_c_to_p = _as_tuple(p.k_c_to_p, name="k_c_to_p", expected_len=len(p.peripheral_names))
    k_p_to_c = _as_tuple(p.k_p_to_c, name="k_p_to_c", expected_len=len(p.peripheral_names))
    k_elim_p = _as_tuple(p.k_elim_p, name="k_elim_p", expected_len=len(p.peripheral_names))

    Kcore = _build_mammillary_K(
        t_unit=p.t_unit,
        k_elim_c=p.k_elim_c,
        k_c_to_p=k_c_to_p,
        k_p_to_c=k_p_to_c,
        k_elim_p=k_elim_p,
    )
    if not is_hurwitz(Kcore):
        raise ValueError("Kcore is not Hurwitz (unstable LTI system).")

    Bcore = np.zeros((p.n_core(), 1), dtype=float)
    Bcore[0, 0] = 1.0
    Bcore = as_float_matrix(Bcore, name="Bcore")

    core_vols = tuple(p.V_peripheral)
    Cs_core = _build_concentration_observers(
        state_names=p.state_names_core(),
        central_name=p.central_name,
        Vc=p.Vc,
        V_peripheral_all=core_vols,
        V_unit=p.V_unit,
    )

    # Build the extended realization generically: additional peripheral states
    # first, depot last when present.
    k_c_to_p_ext = (*k_c_to_p, *_as_tuple(p.k_c_to_p_extra, name="k_c_to_p_extra", expected_len=len(p.extra_peripheral_names)))
    k_p_to_c_ext = (*k_p_to_c, *_as_tuple(p.k_p_to_c_extra, name="k_p_to_c_extra", expected_len=len(p.extra_peripheral_names)))
    k_elim_p_ext = (*k_elim_p, *_as_tuple(p.k_elim_p_extra, name="k_elim_p_extra", expected_len=len(p.extra_peripheral_names)))

    Kbase_ext = _build_mammillary_K(
        t_unit=p.t_unit,
        k_elim_c=p.k_elim_c,
        k_c_to_p=k_c_to_p_ext,
        k_p_to_c=k_p_to_c_ext,
        k_elim_p=k_elim_p_ext,
    )

    if p.include_depot_in_extension:
        Kext = np.zeros((p.n_ext(), p.n_ext()), dtype=float)
        Kext[: Kbase_ext.shape[0], : Kbase_ext.shape[1]] = Kbase_ext
        depot_idx = p.n_ext() - 1
        Kext[0, depot_idx] = float(p.ka1().to(1 / p.t_unit).magnitude)
        Kext[depot_idx, depot_idx] = -float(_require_defined(p.ka, "ka").to(1 / p.t_unit).magnitude)

        Bext = np.zeros((p.n_ext(), 1), dtype=float)
        Bext[depot_idx, 0] = 1.0
    else:
        Kext = Kbase_ext
        Bext = np.zeros((p.n_ext(), 1), dtype=float)
        Bext[0, 0] = 1.0

    Kext = as_float_matrix(Kext, name="Kext")
    Bext = as_float_matrix(Bext, name="Bext")

    if not is_hurwitz(Kext):
        raise ValueError("Kext is not Hurwitz (unstable LTI system).")

    ext_vols = (*tuple(p.V_peripheral), *tuple(p.V_peripheral_extra))
    if p.include_depot_in_extension:
        ext_vols = (*ext_vols, None)
    Cs_ext = _build_concentration_observers(
        state_names=p.state_names_ext(),
        central_name=p.central_name,
        Vc=p.Vc,
        V_peripheral_all=ext_vols,
        V_unit=p.V_unit,
    )
    if p.include_depot_in_extension:
        row = np.zeros((1, p.n_ext()), dtype=float)
        row[0, p.n_ext() - 1] = 1.0
        Cs_ext[p.depot_name] = row

    meta = dict(
        model="MammillaryLTI",
        variant="extended",
        extension=dict(
            has_depot=bool(p.include_depot_in_extension),
            extra_peripheral_names=p.extra_peripheral_names,
        ),
        core=dict(
            K=Kcore,
            B=Bcore,
            Cs=Cs_core,
            state_names=p.state_names_core(),
            input_names=p.input_names_core(),
        ),
        Cs=Cs_ext,
        t_unit=p.t_unit,
        A_unit=p.A_unit,
        u_unit=p.u_unit,
        V_unit=p.V_unit,
        state_names=p.state_names_ext(),
        input_names=p.input_names_ext(),
    )

    return LinMatrices(K=Kext, B=Bext, meta=meta)


def make_model(params: Optional[MammillaryLTIParams] = None) -> LinModel:
    """Factory returning the PKMetrics ``LinModel`` wrapper."""
    p = nominal_params() if params is None else params
    return LinModel(
        name="MammillaryLTI",
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext(),
        input_names=p.input_names_ext(),
    )
