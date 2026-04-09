"""
Generic PBPK LTI template for a single compound with flow-limited tissues.

This template builds a linear PBPK model with:
- one venous/central blood state,
- ``n`` flow-limited tissue states (encoded by tuple lengths),
- optional intrinsic tissue clearance,
- an optional generic extension that may add:
  - one or more extra flow-limited tissues,
  - a depot state,
  - or both.

Suggested tissue-level parameters
---------------------------------
For each tissue ``i`` the template expects:
- ``V_tissue[i]``              : tissue volume
- ``Q_tissue[i]``              : perfusion flow
- ``Kp_tissue_to_venous[i]``   : tissue / venous partition coefficient
- ``CLint_tissue[i]``          : intrinsic tissue clearance
- ``fu``                       : unbound fraction (global in this template)

State equations
---------------
The default core template uses amount coordinates:

    C_v  = A_v / Vvenous
    C_ti = A_ti / V_tissue[i]

    dA_v/dt  = - sum_i Q_i C_v + sum_i Q_i C_ti / Kp_i - CL_systemic C_v + u(t)
    dA_ti/dt =   Q_i C_v - Q_i C_ti / Kp_i - fu CLint_i C_ti / Kp_i

This is linear in the state amounts.

Notes
-----
- This is intentionally a compact LTI PBPK template, not a complete whole-body
  physiology library.
- The extension is generic: ``Kext`` may add tissues, a depot, or both.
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
    if value is UNSET or value is None:
        raise ValueError(
            f"Parameter {name!r} is undefined. Replace UNSET with a concrete value "
            "before building the model."
        )
    return value


def _as_tuple(values: Sequence[Any], *, name: str, expected_len: int) -> Tuple[Any, ...]:
    out = tuple(values)
    if len(out) != expected_len:
        raise ValueError(f"{name} must have length {expected_len}, got {len(out)}.")
    return out


def _to_volume(value: Any, *, name: str, V_unit: Any) -> float:
    val = _require_defined(value, name)
    return float(val.to(V_unit).magnitude)


def _to_flow(value: Any, *, name: str, V_unit: Any, t_unit: Any) -> float:
    val = _require_defined(value, name)
    return float(val.to(V_unit / t_unit).magnitude)


def _to_dimless(value: Any, *, name: str) -> float:
    val = _require_defined(value, name)
    if hasattr(val, "to"):
        try:
            return float(val.to(ureg.dimensionless).magnitude)
        except Exception:
            pass
    return float(val)


@dataclass(frozen=True)
class PBPKFlowLimitedLTIParams:
    """Template parameters for a single-compound flow-limited PBPK model.

    Undefined parameters
    --------------------
    Required fields default to ``UNSET`` on purpose. The resulting error
    messages make it obvious which physiological quantity still needs a value.
    """

    # --- Core tissues (n = len(tissue_names)) ---
    tissue_names: Tuple[str, ...] = ("Liver", "Kidney")

    Vvenous: Any = UNSET
    V_tissue: Tuple[Any, ...] = (UNSET, UNSET)
    Q_tissue: Tuple[Any, ...] = (UNSET, UNSET)
    Kp_tissue_to_venous: Tuple[Any, ...] = (UNSET, UNSET)
    CLint_tissue: Tuple[Any, ...] = (0.0 * ureg.L / ureg.h, 0.0 * ureg.L / ureg.h)

    fu: Any = 1.0
    CL_systemic: Any = 0.0 * ureg.L / ureg.h

    # --- Optional extension by additional FLT tissues ---
    extra_tissue_names: Tuple[str, ...] = ()
    V_tissue_extra: Tuple[Any, ...] = ()
    Q_tissue_extra: Tuple[Any, ...] = ()
    Kp_tissue_to_venous_extra: Tuple[Any, ...] = ()
    CLint_tissue_extra: Tuple[Any, ...] = ()

    # --- Optional depot extension ---
    include_depot_in_extension: bool = False
    ka: Any = UNSET
    F: float = 1.0
    depot_name: str = "Depot"

    # --- Canonical units used by PKMetrics ---
    t_unit: Any = ureg.h
    A_unit: Any = ureg.mg
    u_unit: Any = A_unit / t_unit
    V_unit: Any = ureg.L

    venous_name: str = "Venous"

    def n_core(self) -> int:
        return 1 + len(self.tissue_names)

    def n_ext(self) -> int:
        n = 1 + len(self.tissue_names) + len(self.extra_tissue_names)
        if self.include_depot_in_extension:
            n += 1
        return n

    def state_names_core(self) -> Tuple[str, ...]:
        return (self.venous_name, *self.tissue_names)

    def state_names_ext(self) -> Tuple[str, ...]:
        names = [self.venous_name, *self.tissue_names, *self.extra_tissue_names]
        if self.include_depot_in_extension:
            names.append(self.depot_name)
        return tuple(names)

    def input_names_core(self) -> Tuple[str, ...]:
        return ("u_venous",)

    def input_names_ext(self) -> Tuple[str, ...]:
        if self.include_depot_in_extension:
            return ("u_depot",)
        return ("u_venous",)

    def ka1(self):
        ka = _require_defined(self.ka, "ka")
        return (self.F * ka).to(1 / self.t_unit)

    def ka0(self):
        ka = _require_defined(self.ka, "ka")
        return (ka - (self.F * ka)).to(1 / self.t_unit)


def nominal_params() -> PBPKFlowLimitedLTIParams:
    return PBPKFlowLimitedLTIParams()


def _validate_lengths(p: PBPKFlowLimitedLTIParams) -> None:
    n = len(p.tissue_names)
    _as_tuple(p.V_tissue, name="V_tissue", expected_len=n)
    _as_tuple(p.Q_tissue, name="Q_tissue", expected_len=n)
    _as_tuple(p.Kp_tissue_to_venous, name="Kp_tissue_to_venous", expected_len=n)
    _as_tuple(p.CLint_tissue, name="CLint_tissue", expected_len=n)

    n_extra = len(p.extra_tissue_names)
    _as_tuple(p.V_tissue_extra, name="V_tissue_extra", expected_len=n_extra)
    _as_tuple(p.Q_tissue_extra, name="Q_tissue_extra", expected_len=n_extra)
    _as_tuple(
        p.Kp_tissue_to_venous_extra,
        name="Kp_tissue_to_venous_extra",
        expected_len=n_extra,
    )
    _as_tuple(p.CLint_tissue_extra, name="CLint_tissue_extra", expected_len=n_extra)


def _build_pbpk_flt_K(
    *,
    Vvenous: Any,
    V_tissue: Sequence[Any],
    Q_tissue: Sequence[Any],
    Kp_tissue_to_venous: Sequence[Any],
    CLint_tissue: Sequence[Any],
    fu: Any,
    CL_systemic: Any,
    V_unit: Any,
    t_unit: Any,
) -> np.ndarray:
    """Build the PBPK flow-limited ``K`` matrix in float magnitude form."""
    n_tissues = len(tuple(V_tissue))
    K = np.zeros((1 + n_tissues, 1 + n_tissues), dtype=float)

    vv = _to_volume(Vvenous, name="Vvenous", V_unit=V_unit)
    fu_f = _to_dimless(fu, name="fu")
    cl_sys = _to_flow(CL_systemic, name="CL_systemic", V_unit=V_unit, t_unit=t_unit)

    K[0, 0] -= cl_sys / vv

    for i, (vt_i, q_i, kp_i, clint_i) in enumerate(
        zip(V_tissue, Q_tissue, Kp_tissue_to_venous, CLint_tissue, strict=True),
        start=1,
    ):
        vt = _to_volume(vt_i, name=f"V_tissue[{i-1}]", V_unit=V_unit)
        q = _to_flow(q_i, name=f"Q_tissue[{i-1}]", V_unit=V_unit, t_unit=t_unit)
        kp = _to_dimless(kp_i, name=f"Kp_tissue_to_venous[{i-1}]")
        clint = _to_flow(
            clint_i,
            name=f"CLint_tissue[{i-1}]",
            V_unit=V_unit,
            t_unit=t_unit,
        )

        if kp <= 0.0:
            raise ValueError(f"Kp_tissue_to_venous[{i-1}] must be > 0.")

        # Venous -> tissue
        K[0, 0] -= q / vv
        K[i, 0] += q / vv

        # Tissue -> venous + intrinsic elimination
        out_t = (q / (kp * vt)) + (fu_f * clint / (kp * vt))
        K[0, i] += q / (kp * vt)
        K[i, i] -= out_t

    return as_float_matrix(K, name="K")


def _build_pbpk_observers(
    *,
    state_names: Sequence[str],
    Vvenous: Any,
    V_tissue_all: Sequence[Any],
    V_unit: Any,
    depot_name: str | None = None,
) -> Dict[str, np.ndarray]:
    """Build concentration observers from declared volumes."""
    names = tuple(state_names)
    n = len(names)
    Cs: Dict[str, np.ndarray] = {}

    inv_vv = 1.0 / magnitude_in(_require_defined(Vvenous, "Vvenous"), V_unit)
    row = np.zeros((1, n), dtype=float)
    row[0, 0] = inv_vv
    Cs["C_venous"] = row

    for i, (name, vol) in enumerate(zip(names[1:], V_tissue_all, strict=False), start=1):
        if name == depot_name or vol in (UNSET, None):
            continue
        inv_v = 1.0 / magnitude_in(_require_defined(vol, f"volume for {name}"), V_unit)
        row = np.zeros((1, n), dtype=float)
        row[0, i] = inv_v
        Cs[f"C_{name.lower()}"] = row

    Cs["A_total"] = np.ones((1, n), dtype=float)
    return Cs


def build_matrices(p: PBPKFlowLimitedLTIParams) -> LinMatrices:
    """Build matrices for the flow-limited PBPK template.

    The extension is generic and may add extra FLT tissues and/or a depot.
    Both core and extended realizations are checked with ``is_hurwitz``.
    """
    _validate_lengths(p)

    V_tissue_core = _as_tuple(p.V_tissue, name="V_tissue", expected_len=len(p.tissue_names))
    Q_tissue_core = _as_tuple(p.Q_tissue, name="Q_tissue", expected_len=len(p.tissue_names))
    Kp_core = _as_tuple(
        p.Kp_tissue_to_venous,
        name="Kp_tissue_to_venous",
        expected_len=len(p.tissue_names),
    )
    CLint_core = _as_tuple(
        p.CLint_tissue,
        name="CLint_tissue",
        expected_len=len(p.tissue_names),
    )

    Kcore = _build_pbpk_flt_K(
        Vvenous=p.Vvenous,
        V_tissue=V_tissue_core,
        Q_tissue=Q_tissue_core,
        Kp_tissue_to_venous=Kp_core,
        CLint_tissue=CLint_core,
        fu=p.fu,
        CL_systemic=p.CL_systemic,
        V_unit=p.V_unit,
        t_unit=p.t_unit,
    )
    if not is_hurwitz(Kcore):
        raise ValueError("Kcore is not Hurwitz (unstable LTI system).")

    Bcore = np.zeros((p.n_core(), 1), dtype=float)
    Bcore[0, 0] = 1.0
    Bcore = as_float_matrix(Bcore, name="Bcore")

    Cs_core = _build_pbpk_observers(
        state_names=p.state_names_core(),
        Vvenous=p.Vvenous,
        V_tissue_all=V_tissue_core,
        V_unit=p.V_unit,
    )

    V_tissue_ext = (
        *V_tissue_core,
        *_as_tuple(p.V_tissue_extra, name="V_tissue_extra", expected_len=len(p.extra_tissue_names)),
    )
    Q_tissue_ext = (
        *Q_tissue_core,
        *_as_tuple(p.Q_tissue_extra, name="Q_tissue_extra", expected_len=len(p.extra_tissue_names)),
    )
    Kp_ext = (
        *Kp_core,
        *_as_tuple(
            p.Kp_tissue_to_venous_extra,
            name="Kp_tissue_to_venous_extra",
            expected_len=len(p.extra_tissue_names),
        ),
    )
    CLint_ext = (
        *CLint_core,
        *_as_tuple(p.CLint_tissue_extra, name="CLint_tissue_extra", expected_len=len(p.extra_tissue_names)),
    )

    Kbase_ext = _build_pbpk_flt_K(
        Vvenous=p.Vvenous,
        V_tissue=V_tissue_ext,
        Q_tissue=Q_tissue_ext,
        Kp_tissue_to_venous=Kp_ext,
        CLint_tissue=CLint_ext,
        fu=p.fu,
        CL_systemic=p.CL_systemic,
        V_unit=p.V_unit,
        t_unit=p.t_unit,
    )

    if p.include_depot_in_extension:
        Kext = np.zeros((p.n_ext(), p.n_ext()), dtype=float)
        Kext[: Kbase_ext.shape[0], : Kbase_ext.shape[1]] = Kbase_ext
        depot_idx = p.n_ext() - 1
        Kext[0, depot_idx] = float(p.ka1().to(1 / p.t_unit).magnitude)
        Kext[depot_idx, depot_idx] = -float(_require_defined(p.ka, "ka").to(1 / p.t_unit).magnitude)

        Bext = np.zeros((p.n_ext(), 1), dtype=float)
        Bext[depot_idx, 0] = 1.0
        V_obs_ext = (*V_tissue_ext, None)
    else:
        Kext = Kbase_ext
        Bext = np.zeros((p.n_ext(), 1), dtype=float)
        Bext[0, 0] = 1.0
        V_obs_ext = V_tissue_ext

    Kext = as_float_matrix(Kext, name="Kext")
    Bext = as_float_matrix(Bext, name="Bext")

    if not is_hurwitz(Kext):
        raise ValueError("Kext is not Hurwitz (unstable LTI system).")

    Cs_ext = _build_pbpk_observers(
        state_names=p.state_names_ext(),
        Vvenous=p.Vvenous,
        V_tissue_all=V_obs_ext,
        V_unit=p.V_unit,
        depot_name=p.depot_name if p.include_depot_in_extension else None,
    )
    if p.include_depot_in_extension:
        row = np.zeros((1, p.n_ext()), dtype=float)
        row[0, p.n_ext() - 1] = 1.0
        Cs_ext[p.depot_name] = row

    meta = dict(
        model="PBPKFlowLimitedLTI",
        variant="extended",
        extension=dict(
            has_depot=bool(p.include_depot_in_extension),
            extra_tissue_names=p.extra_tissue_names,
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


def make_model(params: Optional[PBPKFlowLimitedLTIParams] = None) -> LinModel:
    """Factory returning the PKMetrics ``LinModel`` wrapper."""
    p = nominal_params() if params is None else params
    return LinModel(
        name="PBPKFlowLimitedLTI",
        params=p,
        builder=build_matrices,
        state_names=p.state_names_ext(),
        input_names=p.input_names_ext(),
    )
