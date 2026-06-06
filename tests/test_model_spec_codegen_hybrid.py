from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from core.models_py.linmodels import LinMatrices
from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_codegen import (
    NonlinearModelSpecCodegenError,
    generate_nonlinear_model_source,
    write_nonlinear_model_module,
)

pytestmark = pytest.mark.sandbox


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
Bind = kon * Cc * R

RHS:
d/dt Ac = u_c - (CL/Vc)*Ac - Bind + koff*Cplx
d/dt R = -Bind + koff*Cplx
d/dt Cplx = Bind - (koff + kint)*Cplx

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
g[Ac] = -Bind + koff*Cplx
g[R] = -Bind + koff*Cplx
g[Cplx] = Bind

META:
family = simple_tmdd
coordinate_system = amount
hybrid_note = explicit split decomposition
"""


NONLINEAR_ONLY_SPEC = HYBRID_SPEC.split("HYBRID INPUTS:", 1)[0]


def _spec(text=HYBRID_SPEC):
    return parse_model_spec(text)


def _import_module(path, name="generated_simple_tmdd_hybrid"):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


def _module(tmp_path, text=HYBRID_SPEC, name="generated_simple_tmdd_hybrid"):
    path = write_nonlinear_model_module(
        _spec(text),
        output_dir=tmp_path,
        module_name=name,
        overwrite=True,
    )
    return _import_module(path, name)


def test_generate_hybrid_source_contains_expected_parameterized_api():
    source = generate_nonlinear_model_source(_spec())

    for expected in (
        "def build_rhs",
        "def make_model",
        "def build_hybrid",
        "def make_model_hybrid",
        "HybridLinNLModel",
        "LinMatrices",
        "p.CL",
        "p.Vc",
    ):
        assert expected in source
    assert "K = np.zeros" in source
    assert "B = np.zeros" in source
    assert "K = np.array" not in source
    assert "B = np.array" not in source


def test_generated_hybrid_source_compiles_is_deterministic_and_length_controlled():
    source = generate_nonlinear_model_source(_spec())

    compile(source, "<generated>", "exec")
    assert source == generate_nonlinear_model_source(_spec())
    assert [(i, len(line)) for i, line in enumerate(source.splitlines(), 1)
            if len(line) > 88] == []


def test_persisted_simple_tmdd_hybrid_source_is_length_controlled(tmp_path):
    spec_path = (
        Path(__file__).resolve().parents[1]
        / "core"
        / "models_py"
        / "model_specs"
        / "simple_tmdd_hybrid.modelspec"
    )
    spec = parse_model_spec(spec_path.read_text(encoding="utf-8"))

    source = generate_nonlinear_model_source(spec)

    compile(source, "<generated-simple-tmdd-hybrid>", "exec")
    assert source == generate_nonlinear_model_source(spec)
    assert [
        (line_number, len(line))
        for line_number, line in enumerate(source.splitlines(), 1)
        if len(line) > 88
    ] == []
    module = _module(
        tmp_path,
        spec_path.read_text(encoding="utf-8"),
        "generated_persisted_simple_tmdd_hybrid",
    )
    _, meta = module.build_rhs(module.nominal_params())
    assert meta["declared_meta"] == dict(spec.meta)


def test_write_generated_hybrid_module_and_import(tmp_path):
    module = _module(tmp_path)

    for name in (
        "nominal_params",
        "build_rhs",
        "make_model",
        "build_hybrid",
        "make_model_hybrid",
    ):
        assert hasattr(module, name)


def test_generated_build_hybrid_nominal_k_b_and_metadata(tmp_path):
    module = _module(tmp_path)
    mats, g = module.build_hybrid(module.nominal_params())

    assert isinstance(mats, LinMatrices)
    assert callable(g)
    assert_allclose(
        mats.K,
        [[-0.2 / 3.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, -0.15]],
    )
    assert_allclose(mats.B, [[1.0], [0.0], [0.0]])
    assert mats.K.shape == (3, 3)
    assert mats.B.shape == (3, 1)
    assert mats.K.dtype == np.dtype(float)
    assert mats.B.dtype == np.dtype(float)
    assert np.isfinite(mats.K).all()
    assert np.isfinite(mats.B).all()
    assert mats.meta["model_kind"] == "hybrid"
    assert mats.meta["input_names"] == ("u_c",)
    assert mats.meta["hybrid_input_names"] == ("u_c",)
    assert mats.meta["nonlinear_input_names"] == ("u_c",)
    assert mats.meta["state_names"] == ("Ac", "R", "Cplx")
    assert mats.meta["output_names"] == ("Cp", "Complex")
    assert set(mats.meta["observable_units"]) == {"Cp", "Complex"}
    assert mats.meta["state_constraints"]["Ac"] == "nonnegative"
    assert mats.meta["declared_meta"]["hybrid_note"] == "explicit split decomposition"


def test_generated_hybrid_k_b_are_parameterized(tmp_path):
    module = _module(tmp_path)
    nominal = module.nominal_params()
    changed = replace(nominal, CL=0.4 * nominal.V_unit / nominal.t_unit)

    mats_nominal, _ = module.build_hybrid(nominal)
    mats_changed, _ = module.build_hybrid(changed)

    assert mats_nominal.K[0, 0] == pytest.approx(-0.2 / 3.0)
    assert mats_changed.K[0, 0] == pytest.approx(-0.4 / 3.0)
    assert mats_changed.K[2, 2] == pytest.approx(mats_nominal.K[2, 2])
    assert_allclose(mats_changed.B, mats_nominal.B)


def test_generated_hybrid_g_is_parameterized(tmp_path):
    module = _module(tmp_path)
    nominal = module.nominal_params()
    changed = replace(
        nominal,
        kon=1.6 * nominal.V_unit / (nominal.A_unit * nominal.t_unit),
    )
    _, g_nominal = module.build_hybrid(nominal)
    _, g_changed = module.build_hybrid(changed)
    A = np.array([9.0, 1.0, 0.5])

    assert_allclose(g_nominal(A, 0.0, None), [-2.35, -2.35, 2.4])
    assert_allclose(g_changed(A, 0.0, None), [-4.75, -4.75, 4.8])


def test_generated_g_numeric_values_none_input_and_bad_shapes(tmp_path):
    module = _module(tmp_path)
    _, g = module.build_hybrid(module.nominal_params())
    A = np.array([9.0, 1.0, 0.5])

    out = g(A, 0.0, np.array([0.2]))
    assert_allclose(out, [-2.35, -2.35, 2.4])
    assert out.shape == (3,)
    assert out.dtype == np.dtype(float)
    assert np.isfinite(out).all()
    assert_allclose(g(A, 0.0, None), [-2.35, -2.35, 2.4])
    with pytest.raises(ValueError, match=r"A has length 1, expected 3"):
        g(np.array([1.0]), 0.0, None)
    with pytest.raises(ValueError, match=r"u_t has length 2, expected 1"):
        g(A, 0.0, np.array([1.0, 2.0]))


def test_generated_make_model_hybrid_builds_hybrid_system(tmp_path):
    module = _module(tmp_path)

    system = module.make_model_hybrid().build()

    assert system.mats.K.shape == (3, 3)
    assert system.mats.B.shape == (3, 1)
    assert_allclose(system.g(np.array([9.0, 1.0, 0.5]), 0.0, None), [-2.35, -2.35, 2.4])


def test_nonlinear_only_spec_still_has_no_hybrid_api(tmp_path):
    source = generate_nonlinear_model_source(_spec(NONLINEAR_ONLY_SPEC))
    module = _module(tmp_path, NONLINEAR_ONLY_SPEC, "generated_nonlinear_only")

    assert "HybridLinNLModel" not in source
    assert "LinMatrices" not in source
    assert not hasattr(module, "build_hybrid")
    assert not hasattr(module, "make_model_hybrid")


DIFFERENT_INPUTS_SPEC = """
MODEL: DifferentInputs
TYPE: nonlinear
VERSION: 0.1
UNITS:
time: h
amount: mg
input: mg/h
PARAMETERS:
k = 0.5 1/h
STATES:
A
INPUTS:
u_nl
RHS:
d/dt A = u_nl - k*A
HYBRID INPUTS:
u_h
HYBRID K NONZERO:
K[A,A] = -k
HYBRID B NONZERO:
B[A,u_h] = 1
HYBRID G:
g[A] = u_h
"""


def test_hybrid_input_names_may_differ_from_nonlinear_inputs(tmp_path):
    module = _module(tmp_path, DIFFERENT_INPUTS_SPEC, "generated_different_inputs")
    p = module.nominal_params()
    rhs, rhs_meta = module.build_rhs(p)
    mats, g = module.build_hybrid(p)

    assert p.input_names == ("u_nl",)
    assert p.hybrid_input_names == ("u_h",)
    assert rhs_meta["input_names"] == ("u_nl",)
    assert rhs_meta["hybrid_input_names"] == ("u_h",)
    assert mats.meta["input_names"] == ("u_h",)
    assert mats.meta["hybrid_input_names"] == ("u_h",)
    assert mats.meta["nonlinear_input_names"] == ("u_nl",)
    assert_allclose(rhs(np.array([2.0]), 0.0, np.array([3.0])), [2.0])
    assert_allclose(g(np.array([2.0]), 0.0, np.array([3.0])), [3.0])
    assert_allclose(rhs(np.array([2.0]), 0.0, None), [-1.0])
    assert_allclose(g(np.array([2.0]), 0.0, None), [0.0])
    with pytest.raises(ValueError, match=r"u_t has length 2, expected 1"):
        rhs(np.array([2.0]), 0.0, np.array([1.0, 2.0]))
    with pytest.raises(ValueError, match=r"u_t has length 2, expected 1"):
        g(np.array([2.0]), 0.0, np.array([1.0, 2.0]))


def test_hybrid_codegen_fails_if_used_aux_has_unavailable_input():
    bad = DIFFERENT_INPUTS_SPEC.replace(
        "RHS:\n",
        "AUX:\nAuxBad = u_nl\nRHS:\n",
    ).replace("g[A] = u_h", "g[A] = AuxBad")

    with pytest.raises(
        NonlinearModelSpecCodegenError,
        match=r"AuxBad.*unavailable nonlinear input.*u_nl",
    ):
        generate_nonlinear_model_source(_spec(bad))


def test_codegen_refuses_overwrite_for_hybrid(tmp_path):
    write_nonlinear_model_module(
        _spec(), output_dir=tmp_path, module_name="generated_hybrid"
    )
    with pytest.raises(NonlinearModelSpecCodegenError, match="overwrite"):
        write_nonlinear_model_module(
            _spec(), output_dir=tmp_path, module_name="generated_hybrid"
        )
    assert write_nonlinear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_hybrid",
        overwrite=True,
    ).exists()


def test_generated_hybrid_module_preserves_nonlinear_rhs_api(tmp_path):
    module = _module(tmp_path)
    rhs, meta = module.build_rhs(module.nominal_params())
    system = module.make_model().build()
    expected = [-2.75, -2.35, 2.325]

    assert_allclose(rhs(np.array([9.0, 1.0, 0.5]), 0.0, np.array([0.2])), expected)
    assert_allclose(
        system.rhs_user(np.array([9.0, 1.0, 0.5]), 0.0, np.array([0.2])),
        expected,
    )
    assert meta["model_kind"] == "nonlinear"
    assert meta["hybrid_input_names"] == ("u_c",)
