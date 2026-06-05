from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace

import pytest
from numpy.testing import assert_allclose

pytestmark = pytest.mark.sandbox

from core.models_py.specs import parse_model_spec
from core.models_py.specs.codegen import (
    ModelSpecCodegenError,
    generate_linear_model_source,
    write_linear_model_module,
)


VALID_TWO_COMP_DEPOT_SPEC = """
MODEL: TwoCompDepot
TYPE: linear
VERSION: 0.1

UNITS:
time: h
amount: mg
input: mg/h
volume: L
concentration: mg/L

PARAMETERS:
CL = 1.2 L/h
Vc = 10.0 L
Q  = 2.5 L/h
Vp = 20.0 L
ka = 0.8 1/h

STATES CORE:
Ac
Ap

STATES EXTENDED:
Ac
Ap
Adep

INPUTS CORE:
u_c

INPUTS EXTENDED:
u_c
u_dep

KCORE NONZERO:
K[Ac,Ac] = -(CL/Vc + Q/Vc)
K[Ac,Ap] = Q/Vp
K[Ap,Ac] = Q/Vc
K[Ap,Ap] = -Q/Vp

KEXT NONZERO:
K[Ac,Ac] = -(CL/Vc + Q/Vc)
K[Ac,Ap] = Q/Vp
K[Ac,Adep] = ka
K[Ap,Ac] = Q/Vc
K[Ap,Ap] = -Q/Vp
K[Adep,Adep] = -ka

BCORE NONZERO:
B[Ac,u_c] = 1

BEXT NONZERO:
B[Ac,u_c] = 1
B[Adep,u_dep] = 1

OBSERVABLES CORE:
Cp = Ac / Vc
A_total = Ac + Ap

OBSERVABLES EXTENDED:
Cp = Ac / Vc
A_total = Ac + Ap + Adep
"""


def _spec():
    return parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC)


def _replace_spec(old: str, new: str):
    assert old in VALID_TWO_COMP_DEPOT_SPEC
    return parse_model_spec(VALID_TWO_COMP_DEPOT_SPEC.replace(old, new, 1))


def _import_module(path, name: str = "generated_two_comp_depot"):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    return module


def test_generate_linear_model_source_contains_expected_api():
    source = generate_linear_model_source(_spec())

    assert "class TwoCompDepotParams" in source
    assert "def nominal_params" in source
    assert "def build_matrices" in source
    assert "def make_model" in source
    assert "LinMatrices" in source
    assert "LinModel" in source
    assert "state_names_core" in source
    assert "state_names_ext" in source
    assert "Cs_core" in source
    assert "Cs_ext" in source


def test_generated_source_compiles():
    source = generate_linear_model_source(_spec())

    compile(source, "<generated>", "exec")


def test_generated_source_lines_are_length_controlled():
    source = generate_linear_model_source(_spec())
    long_lines = [
        (line_number, len(line), line)
        for line_number, line in enumerate(source.splitlines(), start=1)
        if len(line) > 88
    ]

    assert long_lines == []
    assert "_to_magnitude(\n" in source
    assert "np.array(\n" in source


def test_generate_linear_model_source_is_deterministic():
    spec = _spec()

    assert generate_linear_model_source(spec) == generate_linear_model_source(spec)


def test_write_generated_module_and_import(tmp_path):
    path = write_linear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )

    module = _import_module(path)

    assert hasattr(module, "nominal_params")
    assert hasattr(module, "build_matrices")
    assert hasattr(module, "make_model")


def test_generated_build_matrices_numeric_values(tmp_path):
    path = write_linear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )
    module = _import_module(path)

    mats = module.build_matrices(module.nominal_params())

    expected_core_k = [
        [-(0.12 + 0.25), 0.125],
        [0.25, -0.125],
    ]
    expected_ext_k = [
        [-(0.12 + 0.25), 0.125, 0.8],
        [0.25, -0.125, 0.0],
        [0.0, 0.0, -0.8],
    ]
    expected_core_b = [[1.0], [0.0]]
    expected_ext_b = [
        [1.0, 0.0],
        [0.0, 0.0],
        [0.0, 1.0],
    ]

    assert_allclose(mats.meta["core"]["K"], expected_core_k)
    assert_allclose(mats.meta["core"]["B"], expected_core_b)
    assert_allclose(mats.K, expected_ext_k)
    assert_allclose(mats.B, expected_ext_b)
    assert_allclose(mats.meta["core"]["Cs"]["Cp"], [[0.1, 0.0]])
    assert_allclose(mats.meta["core"]["Cs"]["A_total"], [[1.0, 1.0]])
    assert_allclose(mats.meta["Cs"]["Cp"], [[0.1, 0.0, 0.0]])
    assert_allclose(mats.meta["Cs"]["A_total"], [[1.0, 1.0, 1.0]])


def test_generated_make_model_builds(tmp_path):
    path = write_linear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )
    module = _import_module(path)

    model = module.make_model()
    system = model.build()

    assert system.mats.K.shape == (3, 3)
    assert system.mats.B.shape == (3, 2)
    assert "core" in system.mats.meta
    assert system.mats.meta["core"]["K"].shape == (2, 2)
    assert_allclose(system.mats.meta["Cs"]["Cp"], [[0.1, 0.0, 0.0]])

    core_system = system.core()

    assert_allclose(core_system.mats.meta["Cs"]["Cp"], [[0.1, 0.0]])
    assert_allclose(core_system.mats.meta["Cs"]["A_total"], [[1.0, 1.0]])


def test_codegen_refuses_overwrite(tmp_path):
    spec = _spec()
    write_linear_model_module(
        spec,
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )

    with pytest.raises(ModelSpecCodegenError):
        write_linear_model_module(
            spec,
            output_dir=tmp_path,
            module_name="generated_two_comp_depot",
            overwrite=False,
        )

    path = write_linear_model_module(
        spec,
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )
    assert path.exists()


def test_generated_model_is_parameterized(tmp_path):
    path = write_linear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )
    module = _import_module(path)

    p_nom = module.nominal_params()
    p_changed = replace(p_nom, CL=2.4 * module.ureg.L / module.ureg.h)
    mats_nom = module.build_matrices(p_nom)
    mats_changed = module.build_matrices(p_changed)

    assert mats_changed.K[0, 0] != pytest.approx(mats_nom.K[0, 0])
    assert mats_changed.K[0, 0] == pytest.approx(-(0.24 + 0.25))
    assert mats_changed.K[0, 1] == pytest.approx(mats_nom.K[0, 1])


def test_generated_observers_are_parameterized(tmp_path):
    path = write_linear_model_module(
        _spec(),
        output_dir=tmp_path,
        module_name="generated_two_comp_depot",
        overwrite=True,
    )
    module = _import_module(path)

    p_nom = module.nominal_params()
    p_changed = replace(p_nom, Vc=20.0 * module.ureg.L)
    mats_nom = module.build_matrices(p_nom)
    mats_changed = module.build_matrices(p_changed)

    assert_allclose(mats_nom.meta["Cs"]["Cp"], [[0.1, 0.0, 0.0]])
    assert_allclose(mats_changed.meta["Cs"]["Cp"], [[0.05, 0.0, 0.0]])
    assert_allclose(mats_changed.meta["core"]["Cs"]["Cp"], [[0.05, 0.0]])


def test_codegen_rejects_nonlinear_observable():
    spec = _replace_spec("Cp = Ac / Vc", "Cp = Ac * Ap")

    with pytest.raises(ModelSpecCodegenError, match="nonlinear in states"):
        generate_linear_model_source(spec)


def test_codegen_rejects_affine_observable():
    spec = _replace_spec("A_total = Ac + Ap", "A_total = Ac + Ap + 1")

    with pytest.raises(ModelSpecCodegenError, match="constant offsets are not supported"):
        generate_linear_model_source(spec)
