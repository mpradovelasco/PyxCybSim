from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace

import numpy as np
import pytest
from numpy.testing import assert_allclose

from core.models_py.specs import parse_model_spec
from core.models_py.specs.nonlinear_codegen import (
    NonlinearModelSpecCodegenError,
    generate_nonlinear_model_module_from_text,
    generate_nonlinear_model_source,
    write_nonlinear_model_module,
)

pytestmark = pytest.mark.sandbox


VALID_SPEC = """
MODEL: SimpleTMDD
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

META:
family = simple_tmdd
coordinate_system = amount
"""


def _spec():
    return parse_model_spec(VALID_SPEC)


def _import_module(path, name="generated_simple_tmdd"):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


def _module(tmp_path):
    path = write_nonlinear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_simple_tmdd",
        overwrite=True,
    )
    return _import_module(path)


def test_generate_nonlinear_model_source_contains_expected_api():
    source = generate_nonlinear_model_source(_spec())

    for expected in (
        "class SimpleTMDDParams",
        "def nominal_params",
        "def build_rhs",
        "def make_model",
        "NonLinModel",
        "state_names",
        "input_names",
        "observable_units",
    ):
        assert expected in source
    for deferred in ("build_hybrid", "make_model_hybrid", "HybridLinNLModel", "LinMatrices"):
        assert deferred not in source


def test_generated_source_compiles_is_deterministic_and_length_controlled():
    source = generate_nonlinear_model_source(_spec())

    compile(source, "<generated>", "exec")
    assert source == generate_nonlinear_model_source(_spec())
    assert [(i, len(line)) for i, line in enumerate(source.splitlines(), 1)
            if len(line) > 88] == []


def test_write_generated_module_and_import(tmp_path):
    module = _module(tmp_path)

    assert hasattr(module, "nominal_params")
    assert hasattr(module, "build_rhs")
    assert hasattr(module, "make_model")


def test_generate_nonlinear_model_module_from_text(tmp_path):
    path = generate_nonlinear_model_module_from_text(
        VALID_SPEC,
        output_dir=tmp_path,
        module_name="generated_from_text",
    )

    assert path.parent == tmp_path
    assert hasattr(_import_module(path, "generated_from_text"), "build_rhs")


def test_generated_build_rhs_numeric_values(tmp_path):
    module = _module(tmp_path)
    rhs, _ = module.build_rhs(module.nominal_params())

    out = rhs(np.array([9.0, 1.0, 0.5]), 0.0, np.array([0.2]))

    assert_allclose(out, [-2.75, -2.35, 2.325])
    assert out.shape == (3,)
    assert out.dtype == np.dtype(float)
    assert np.isfinite(out).all()


def test_generated_rhs_is_parameterized(tmp_path):
    module = _module(tmp_path)
    nominal = module.nominal_params()
    changed = replace(nominal, CL=0.4 * module.ureg.L / module.ureg.day)
    rhs_nominal, _ = module.build_rhs(nominal)
    rhs_changed, _ = module.build_rhs(changed)
    A = np.array([9.0, 1.0, 0.5])
    u = np.array([0.2])

    out_nominal = rhs_nominal(A, 0.0, u)
    out_changed = rhs_changed(A, 0.0, u)

    assert out_changed[0] == pytest.approx(out_nominal[0] - 0.6)
    assert_allclose(out_changed[1:], out_nominal[1:])


def test_generated_make_model_builds_nonlinmodel(tmp_path):
    module = _module(tmp_path)

    model = module.make_model()
    system = model.build()

    assert callable(system.rhs_user)
    assert system.meta["model_kind"] == "nonlinear"
    assert system.meta["state_names"] == ("Ac", "R", "Cplx")


def test_generated_rhs_shapes_and_none_input(tmp_path):
    module = _module(tmp_path)
    rhs, _ = module.build_rhs(module.nominal_params())
    A = np.array([9.0, 1.0, 0.5])

    with pytest.raises(ValueError, match=r"A has length 1, expected 3"):
        rhs(np.array([1.0]), 0.0, None)
    with pytest.raises(ValueError, match=r"u_t has length 2, expected 1"):
        rhs(A, 0.0, np.array([1.0, 2.0]))
    zero_input = rhs(A, 0.0, None)
    nonzero_input = rhs(A, 0.0, np.array([0.2]))

    assert_allclose(zero_input, [-2.95, -2.35, 2.325])
    assert nonzero_input[0] == pytest.approx(zero_input[0] + 0.2)


def test_generated_meta_contains_constraints_observables_and_no_clipping(tmp_path):
    module = _module(tmp_path)
    _, meta = module.build_rhs(module.nominal_params())

    assert meta["model_kind"] == "nonlinear"
    assert meta["model"] == "SimpleTMDD"
    assert meta["state_names"] == ("Ac", "R", "Cplx")
    assert meta["input_names"] == ("u_c",)
    assert meta["output_names"] == ("Cp", "Complex")
    assert str(meta["t_unit"]) == "day"
    assert str(meta["A_unit"]) == "milligram"
    assert str(meta["u_unit"]) == "milligram / day"
    assert set(meta["observable_units"]) == {"Cp", "Complex"}
    assert meta["state_constraints"]["Ac"] == "nonnegative"
    assert meta["declared_meta"]["family"] == "simple_tmdd"
    assert "clip" not in meta
    assert "maximum" not in generate_nonlinear_model_source(_spec())


def test_codegen_refuses_overwrite_and_rejects_invalid_module_name(tmp_path):
    write_nonlinear_model_module(
        _spec(), output_dir=tmp_path, module_name="generated_simple_tmdd"
    )
    with pytest.raises(NonlinearModelSpecCodegenError, match="overwrite"):
        write_nonlinear_model_module(
            _spec(), output_dir=tmp_path, module_name="generated_simple_tmdd"
        )
    assert write_nonlinear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_simple_tmdd",
        overwrite=True,
    ).exists()
    for name in ("../bad", "bad-name", "123bad"):
        with pytest.raises(NonlinearModelSpecCodegenError, match="module name"):
            generate_nonlinear_model_source(_spec(), module_name=name)
