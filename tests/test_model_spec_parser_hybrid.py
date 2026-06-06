from __future__ import annotations

import pytest

pytestmark = pytest.mark.sandbox

from core.models_py.specs import NonlinearModelSpec, parse_model_spec


HYBRID_SPEC = """
MODEL: SimpleTMDDHybrid
TYPE: nonlinear
VERSION: 0.1

UNITS:
time: day
amount: mg
input: mg/day
volume: L
concentration: mg/L

PARAMETERS:
CL = 0.2 L/day
Vc = 3.0 L
kon = 0.8 L/(mg*day)
koff = 0.1 1/day
kint = 0.05 1/day

STATES:
Ac
R
Cplx

INPUTS:
u_c

AUX:
Cc = Ac / Vc

RHS:
d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx
d/dt R = -kon*Cc*R + koff*Cplx
d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx

OBSERVABLES:
Cp = Ac / Vc
Complex = Cplx

STATE CONSTRAINTS:
Ac: nonnegative
R: nonnegative
Cplx: nonnegative

HYBRID INPUTS:
u_c

HYBRID K NONZERO:
K[Ac,Ac] = -(CL/Vc)
K[Cplx,Cplx] = -(koff + kint)

HYBRID B NONZERO:
B[Ac,u_c] = 1

HYBRID G:
g[Cplx] = kon*Cc*R
g[Ac] = -kon*Cc*R + koff*Cplx
g[R] = -kon*Cc*R + koff*Cplx

META:
family = simple_tmdd
hybrid_note = explicit split decomposition
"""


def test_parse_nonlinear_spec_with_explicit_hybrid_block():
    spec = parse_model_spec(HYBRID_SPEC)

    assert isinstance(spec, NonlinearModelSpec)
    assert spec.hybrid is not None
    assert spec.hybrid.input_names == ("u_c",)
    assert len(spec.hybrid.K_entries) == 2
    assert len(spec.hybrid.B_entries) == 1
    assert len(spec.hybrid.g_entries) == 3
    assert tuple(entry.state for entry in spec.hybrid.g_entries) == ("Ac", "R", "Cplx")
    assert tuple(entry.matrix for entry in spec.hybrid.K_entries) == ("K", "K")
    assert tuple(entry.matrix for entry in spec.hybrid.B_entries) == ("B",)
    assert (spec.hybrid.K_entries[0].row, spec.hybrid.K_entries[0].col) == ("Ac", "Ac")
    assert (spec.hybrid.B_entries[0].row, spec.hybrid.B_entries[0].col) == ("Ac", "u_c")
    assert spec.meta["hybrid_note"] == "explicit split decomposition"
