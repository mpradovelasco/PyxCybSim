from __future__ import annotations

import builtins
import importlib
from pathlib import Path
import sys

import pytest

from core.models_mo.om_wrapper_registry import (
    COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
    COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
    COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID,
    OMWrapperRegistry,
    OMWrapperRegistryError,
    OMWrapperResultMapping,
    OMWrapperSpec,
    combitimetable_smoke_wrapper_spec,
    default_om_wrapper_registry,
    explicit_table_file_wrapper_spec,
    scalar_parameter_override_spec,
    unsupported_dynamic_target_spec,
)


pytestmark = pytest.mark.sandbox


def test_om_wrapper_registry_imports_without_optional_runtime_backends(monkeypatch):
    module_name = "core.models_mo.om_wrapper_registry"
    sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name in {"OMPython", "fmpy"} or name.startswith(("OMPython.", "fmpy.")):
            raise AssertionError(f"unexpected optional runtime import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    module = importlib.import_module(module_name)

    assert module.COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID == (
        "combitimetable_smoke.table_signal"
    )


def test_builtin_combitimetable_smoke_wrapper_spec_is_inert_and_explicit():
    spec = combitimetable_smoke_wrapper_spec()

    assert spec.spec_id == COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID
    assert spec.binding_kind == "explicit_table_file_wrapper"
    assert spec.original_modelica_class is None
    assert spec.simulated_modelica_class == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    assert spec.wrapper_class == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    assert spec.wrapper_source_path == COMBITIMETABLE_SMOKE_WRAPPER_SOURCE
    assert spec.target_input == "table.y[1]"
    assert spec.table_source_type == "combitimetable"
    assert spec.file_parameter_name == "inputFileName"
    assert spec.table_name_parameter_name == "inputTableName"
    assert spec.table_name == "u_in"
    assert spec.columns == (2,)
    assert spec.interpolation == "piecewise_constant"
    assert spec.extrapolation == "hold"
    assert spec.uses_wrapper_class is True
    assert spec.simulates_original_class is False
    assert spec.runtime_ready is True
    assert spec.provenance["generated_modelica_source"] is False
    assert Path("core/models_mo/wrappers/CombiTimeTableSmoke/package.mo").exists()


def test_builtin_registry_registers_combitimetable_smoke_spec_by_id_and_class():
    registry = default_om_wrapper_registry()

    spec = registry.require(COMBITIMETABLE_SMOKE_WRAPPER_SPEC_ID)

    assert spec.wrapper_class == COMBITIMETABLE_SMOKE_WRAPPER_CLASS
    assert registry.get("missing") is None
    assert registry.find_by_simulated_class(COMBITIMETABLE_SMOKE_WRAPPER_CLASS) == (
        spec,
    )


def test_scalar_override_spec_simulates_original_class_without_wrapper():
    mapping = OMWrapperResultMapping(
        "central.c[lvchems.MD]",
        output_alias="central_MD",
        unit="mol/m3",
    )

    spec = scalar_parameter_override_spec(
        spec_id="bicmpk.dose_m_scalar_override",
        modelica_class="CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK",
        parameter_name="desk.Dose.m",
        result_mappings=(mapping,),
        provenance={"classification": "real direct OM scalar override smoke"},
    )

    assert spec.binding_kind == "scalar_parameter_override"
    assert spec.original_modelica_class == (
        "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
    )
    assert spec.simulated_modelica_class == spec.original_modelica_class
    assert spec.wrapper_class is None
    assert spec.target_input == "desk.Dose.m"
    assert spec.table_source_type == "none"
    assert spec.columns == ()
    assert spec.result_mappings[0].output_name == "central_MD"
    assert spec.simulates_original_class is True
    assert spec.uses_wrapper_class is False
    assert spec.runtime_ready is True


def test_unsupported_dynamic_target_spec_records_clear_diagnostic():
    spec = unsupported_dynamic_target_spec(
        spec_id="bicmpk.miV_dynamic_unsupported",
        modelica_class="CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK",
        target_input="desk.Dose.miV",
        diagnostic=(
            "desk.Dose.miV is an input/equation value in the original class; "
            "use a scalar parameter override or an explicit wrapper contract"
        ),
    )

    assert spec.binding_kind == "unsupported"
    assert spec.original_modelica_class == (
        "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
    )
    assert spec.simulated_modelica_class is None
    assert spec.wrapper_class is None
    assert spec.target_input == "desk.Dose.miV"
    assert spec.runtime_ready is False
    assert "explicit wrapper" in spec.diagnostic


def test_registry_rejects_duplicate_specs():
    registry = default_om_wrapper_registry()
    duplicate = combitimetable_smoke_wrapper_spec()

    with pytest.raises(OMWrapperRegistryError, match="duplicate wrapper spec_id"):
        registry.with_spec(duplicate)


def test_registry_rejects_key_spec_id_mismatch():
    spec = combitimetable_smoke_wrapper_spec()

    with pytest.raises(OMWrapperRegistryError, match="does not match"):
        OMWrapperRegistry({"other": spec})


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"wrapper_class": None}, "require wrapper_class"),
        (
            {"simulated_modelica_class": "Other.Wrapper"},
            "must match wrapper_class",
        ),
        (
            {"original_modelica_class": COMBITIMETABLE_SMOKE_WRAPPER_CLASS},
            "distinguish original and simulated",
        ),
        ({"wrapper_source_path": "other/package.mo"}, "core/models_mo/wrappers"),
        ({"file_parameter_name": "bad-name"}, "Modelica reference"),
        ({"table_name_parameter_name": "bad name"}, "Modelica reference"),
        ({"columns": ()}, "at least one table column"),
        ({"columns": (0,)}, "positive integer"),
        ({"generated_wrapper": True}, "generated Modelica wrappers"),
    ],
)
def test_explicit_wrapper_contract_rejects_invalid_shapes(kwargs, message):
    params = {
        "spec_id": "demo.wrapper",
        "binding_kind": "explicit_table_file_wrapper",
        "original_modelica_class": None,
        "simulated_modelica_class": COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        "wrapper_class": COMBITIMETABLE_SMOKE_WRAPPER_CLASS,
        "wrapper_source_path": COMBITIMETABLE_SMOKE_WRAPPER_SOURCE,
        "target_input": "table.y[1]",
        "table_source_type": "combitimetable",
        "file_parameter_name": "inputFileName",
        "table_name_parameter_name": "inputTableName",
        "columns": (2,),
        "interpolation": "piecewise_constant",
        "extrapolation": "hold",
    }
    params.update(kwargs)

    with pytest.raises(OMWrapperRegistryError, match=message):
        OMWrapperSpec(**params)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"original_modelica_class": None}, "require original_modelica_class"),
        (
            {"simulated_modelica_class": "Other.Model"},
            "must simulate the original",
        ),
        ({"wrapper_class": "Demo.Wrapper"}, "must not declare a wrapper"),
        ({"target_input": None}, "require target_input"),
        ({"file_parameter_name": "inputFileName"}, "table-file parameters"),
        ({"columns": (2,)}, "table names or columns"),
        ({"interpolation": "piecewise_constant"}, "table interpolation"),
    ],
)
def test_scalar_override_contract_rejects_wrapper_and_table_fields(kwargs, message):
    params = {
        "spec_id": "demo.scalar",
        "binding_kind": "scalar_parameter_override",
        "original_modelica_class": "Demo.Model",
        "simulated_modelica_class": "Demo.Model",
        "target_input": "k",
    }
    params.update(kwargs)

    with pytest.raises(OMWrapperRegistryError, match=message):
        OMWrapperSpec(**params)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"diagnostic": None}, "require diagnostic"),
        ({"simulated_modelica_class": "Demo.Model"}, "must not declare simulated"),
        ({"wrapper_class": "Demo.Wrapper"}, "must not declare simulated"),
        ({"file_parameter_name": "inputFileName"}, "table-file parameters"),
        ({"columns": (2,)}, "table names or columns"),
    ],
)
def test_unsupported_contract_rejects_executable_fields(kwargs, message):
    params = {
        "spec_id": "demo.unsupported",
        "binding_kind": "unsupported",
        "original_modelica_class": "Demo.Model",
        "target_input": "u",
        "diagnostic": "no wrapper contract exists",
    }
    params.update(kwargs)

    with pytest.raises(OMWrapperRegistryError, match=message):
        OMWrapperSpec(**params)


def test_explicit_table_file_wrapper_helper_preserves_metadata_shape():
    spec = explicit_table_file_wrapper_spec(
        spec_id="demo.table",
        wrapper_class="Demo.TableWrapper",
        wrapper_source_path="core/models_mo/wrappers/CombiTimeTableSmoke/package.mo",
        target_input="source.y[1]",
        file_parameter_name="inputFileName",
        table_name_parameter_name="inputTableName",
        table_name="u_in",
        columns=(2,),
        result_mappings=(OMWrapperResultMapping("y"),),
        scaling={"factor": 1.0},
        provenance={"phase": "unit-test"},
    )

    metadata = spec.to_metadata()

    assert metadata["binding_kind"] == "explicit_table_file_wrapper"
    assert metadata["simulated_modelica_class"] == "Demo.TableWrapper"
    assert metadata["wrapper_class"] == "Demo.TableWrapper"
    assert metadata["file_parameter_name"] == "inputFileName"
    assert metadata["table_name_parameter_name"] == "inputTableName"
    assert metadata["columns"] == [2]
    assert metadata["scaling"] == {"factor": 1.0}
    assert metadata["result_mappings"][0]["modelica_variable"] == "y"
