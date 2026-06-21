from __future__ import annotations

import builtins
import importlib
import sys
from pathlib import Path

import pytest

from core.models_mo.external_dataset_bridge import (
    ExternalDatasetBridgeSpec,
    ExternalIdentityBridgeSpec,
    ExternalVariableBridgeSpec,
    external_outcome_to_bridged_long_dataframe,
)
from core.models_mo.external_timeseries_metrics import (
    ExternalMetricSpec,
    ExternalTimeSeriesAnalysisSpec,
    compute_external_metric_table,
)
from core.models_mo.om_runtime import (
    OMDirectRuntimeBackend,
    OMRuntimeError,
    OMSimulationRequest,
    OMSimulationResult,
    OMVariableRequest,
    om_result_to_external_outcome,
    run_om_external,
    run_om_external_case,
)
from core.models_mo.om_session import OMCommandResult, OMDiagnostic

pytestmark = pytest.mark.sandbox


class FakeOMController:
    def __init__(self, responses: dict[str, object] | None = None):
        self.responses = dict(responses or {})
        self.calls: list[str] = []
        self.closed = False

    def load_cybsim(self, package_mo=None):
        self.calls.append(f"load_cybsim:{package_mo}")
        return OMCommandResult(
            expression="load_cybsim",
            raw_response=True,
            success=True,
            parsed_value=True,
        )

    def class_exists(self, class_name: str):
        self.calls.append(f"class_exists:{class_name}")
        return OMCommandResult(
            expression=f"existClass({class_name})",
            raw_response=True,
            success=True,
            parsed_value=True,
        )

    def send(self, expression: str, *, parsed: bool = True, false_is_error: bool = True):
        self.calls.append(expression)
        if expression == 'OpenModelica.Scripting.cd("")':
            response = "C:/old"
        elif expression.startswith("OpenModelica.Scripting.cd("):
            response = True
        else:
            response = self.responses.get(expression, True)
        if isinstance(response, Exception):
            return OMCommandResult(
                expression=expression,
                raw_response=None,
                success=False,
                parsed_value=None,
                diagnostics=(
                    OMDiagnostic(
                        message=str(response),
                        expression=expression,
                        exception_type=type(response).__name__,
                        exception_message=str(response),
                    ),
                ),
            )
        return OMCommandResult(
            expression=expression,
            raw_response=response,
            success=response if isinstance(response, bool) else None,
            parsed_value=response,
        )

    def close(self):
        self.closed = True


def _request(tmp_path: Path, **kwargs) -> OMSimulationRequest:
    load_cybsim = kwargs.pop("load_cybsim", False)
    require_class_exists = kwargs.pop("require_class_exists", False)
    use_modelica_default_units = kwargs.pop("use_modelica_default_units", True)
    variables = kwargs.pop(
        "variables",
        (OMVariableRequest(name="x", alias="X", unit="mol", role="output"),),
    )
    metadata = kwargs.pop("metadata", {"ID": "case-1"})
    provenance = kwargs.pop("provenance", {})
    return OMSimulationRequest(
        model_class="Demo.Model",
        variables=variables,
        start_time=0.0,
        stop_time=1.0,
        number_of_intervals=2,
        working_directory=tmp_path,
        load_cybsim=load_cybsim,
        require_class_exists=require_class_exists,
        metadata=metadata,
        provenance=provenance,
        use_modelica_default_units=use_modelica_default_units,
        **kwargs,
    )


def _responses() -> dict[str, object]:
    return {
        "simulate(Demo.Model, startTime=0, stopTime=1, numberOfIntervals=2)": "Demo_res.mat",
        "val(x, 0)": 1.0,
        "val(x, 0.5)": 2.0,
        "val(x, 1)": 3.0,
    }


def test_om_runtime_imports_without_optional_runtime_backends(monkeypatch):
    for module_name in ("core.models_mo", "core.models_mo.om_runtime", "OMPython", "fmpy"):
        sys.modules.pop(module_name, None)

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name in {"OMPython", "fmpy"} or name.startswith(("OMPython.", "fmpy.")):
            raise AssertionError(f"import attempted optional backend import: {name}")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)

    importlib.import_module("core.models_mo")
    importlib.import_module("core.models_mo.om_runtime")


def test_variable_request_validation_and_unit_defaults():
    variable = OMVariableRequest(name="central.c[lvchems.MD]", alias="CENTRAL", unit="mol/m3")

    assert variable.output_name == "CENTRAL"
    assert variable.unit_source == "user"

    unknown = OMVariableRequest(name="x")
    assert unknown.unit is None
    assert unknown.unit_source == "unknown"

    with pytest.raises(ValueError, match="non-empty"):
        OMVariableRequest(name="")


def test_simulation_request_generates_and_validates_output_times(tmp_path):
    request = _request(tmp_path)

    assert request.output_times == (0.0, 0.5, 1.0)
    assert request.number_of_intervals == 2

    interval_request = OMSimulationRequest(
        model_class="Demo.Model",
        variables=("x",),
        start_time=0,
        stop_time=1,
        output_interval=0.25,
        working_directory=tmp_path,
    )
    assert interval_request.number_of_intervals == 4
    assert interval_request.output_times == (0.0, 0.25, 0.5, 0.75, 1.0)

    with pytest.raises(ValueError, match="exactly one"):
        OMSimulationRequest(
            model_class="Demo.Model",
            variables=("x",),
            start_time=0,
            stop_time=1,
            number_of_intervals=2,
            output_times=(0, 1),
        )


def test_fake_backend_forms_simulate_and_val_commands(tmp_path):
    controller = FakeOMController(_responses())
    result = OMDirectRuntimeBackend(controller).simulate(_request(tmp_path))

    assert isinstance(result, OMSimulationResult)
    assert result.outputs["X"] == (1.0, 2.0, 3.0)
    assert result.output_units["X"] == "mol"
    assert result.output_unit_sources["X"] == "user"
    assert result.result_file == tmp_path / "Demo_res.mat"
    assert "simulate(Demo.Model, startTime=0, stopTime=1, numberOfIntervals=2)" in controller.calls
    assert "val(x, 0)" in controller.calls
    assert "val(x, 0.5)" in controller.calls
    assert "val(x, 1)" in controller.calls
    assert any(call.startswith("OpenModelica.Scripting.cd(") for call in controller.calls)


def test_load_and_class_checks_are_controlled(tmp_path):
    controller = FakeOMController(_responses())
    request = _request(tmp_path, load_cybsim=True, require_class_exists=True)

    OMDirectRuntimeBackend(controller).simulate(request)

    assert "load_cybsim:None" in controller.calls
    assert "class_exists:Demo.Model" in controller.calls


def test_missing_required_variable_raises_clear_runtime_error(tmp_path):
    controller = FakeOMController(
        {
            "simulate(Demo.Model, startTime=0, stopTime=1, numberOfIntervals=2)": "Demo_res.mat",
            "val(x, 0)": RuntimeError("unknown variable"),
        }
    )

    with pytest.raises(OMRuntimeError, match="did not return all requested values") as excinfo:
        OMDirectRuntimeBackend(controller).simulate(_request(tmp_path))

    assert excinfo.value.diagnostics
    assert excinfo.value.diagnostics[-1].source == "val"


def test_optional_missing_variable_is_diagnostic_not_output(tmp_path):
    controller = FakeOMController(
        {
            "simulate(Demo.Model, startTime=0, stopTime=1, numberOfIntervals=2)": "Demo_res.mat",
            "val(x, 0)": RuntimeError("unknown variable"),
        }
    )
    request = _request(
        tmp_path,
        variables=(OMVariableRequest(name="x", alias="X", required=False),),
    )

    result = OMDirectRuntimeBackend(controller).simulate(request)

    assert result.outputs == {}
    assert any("did not return" in diagnostic.message for diagnostic in result.diagnostics)


def test_modelica_default_and_unknown_unit_policies(tmp_path):
    fallback = _request(
        tmp_path,
        variables=(OMVariableRequest(name="x", alias="X"),),
        use_modelica_default_units=True,
    )
    fallback_result = OMDirectRuntimeBackend(FakeOMController(_responses())).simulate(fallback)
    assert fallback_result.output_units["X"] is None
    assert fallback_result.output_unit_sources["X"] == "modelica_si_default"
    assert fallback_result.metadata["time_unit"] == "s"
    assert fallback_result.metadata["time_unit_source"] == "modelica_si_default"

    unknown = _request(
        tmp_path,
        variables=(OMVariableRequest(name="x", alias="X"),),
        use_modelica_default_units=False,
    )
    unknown_result = OMDirectRuntimeBackend(FakeOMController(_responses())).simulate(unknown)
    assert unknown_result.output_unit_sources["X"] == "unknown"
    assert unknown_result.metadata["time_unit"] is None
    assert unknown_result.metadata["time_unit_source"] == "unknown"


def test_overrides_are_encoded_conservatively(tmp_path):
    controller = FakeOMController(
        {
            'simulate(Demo.Model, startTime=0, stopTime=1, numberOfIntervals=2, simflags="-override k=0.1,x_start=1")': "Demo_res.mat",
            "val(x, 0)": 1.0,
            "val(x, 0.5)": 2.0,
            "val(x, 1)": 3.0,
        }
    )
    request = _request(
        tmp_path,
        parameter_overrides={"k": 0.1},
        start_value_overrides={"x_start": 1.0},
    )

    OMDirectRuntimeBackend(controller).simulate(request)

    assert (
        'simulate(Demo.Model, startTime=0, stopTime=1, numberOfIntervals=2, simflags="-override k=0.1,x_start=1")'
        in controller.calls
    )

    with pytest.raises(OMRuntimeError, match="Unsupported OpenModelica override value type"):
        OMDirectRuntimeBackend(FakeOMController(_responses())).simulate(
            _request(tmp_path, parameter_overrides={"bad": [1, 2, 3]})
        )


def test_om_result_converts_to_external_outcome(tmp_path):
    result = OMDirectRuntimeBackend(FakeOMController(_responses())).simulate(_request(tmp_path))

    outcome = om_result_to_external_outcome(result)

    assert outcome.backend_name == "openmodelica-direct"
    assert outcome.model.backend_family == "openmodelica"
    assert outcome.model.source_model_name == "Demo.Model"
    assert outcome.t == (0.0, 0.5, 1.0)
    assert outcome.values["X"] == (1.0, 2.0, 3.0)
    assert outcome.variables[0].external_name == "x"
    assert outcome.variables[0].name == "X"
    assert outcome.variables[0].unit == "mol"
    assert outcome.variables[0].provenance["unit_source"] == "user"


def test_run_om_external_and_case_helpers(tmp_path):
    backend = OMDirectRuntimeBackend(FakeOMController(_responses()))
    request = _request(tmp_path, metadata={"arm": "A"}, provenance={"source": "unit-test"})

    outcome = run_om_external(request, backend=backend)
    assert outcome.values["X"] == (1.0, 2.0, 3.0)

    case_backend = OMDirectRuntimeBackend(FakeOMController(_responses()))
    case_outcome = run_om_external_case(
        request,
        case_id="case-om-1",
        label="OM case",
        case_metadata={"arm": "B"},
        provenance={"case_source": "test"},
        backend=case_backend,
    )
    assert case_outcome.model.name == "OM case"
    assert case_outcome.provenance["spec"]["case_id"] == "case-om-1"
    assert case_outcome.provenance["spec"]["case_metadata"]["ID"] == "case-om-1"
    assert case_outcome.provenance["spec"]["case_metadata"]["arm"] == "B"


def test_downstream_bridge_and_metrics_compatibility(tmp_path):
    outcome = run_om_external_case(
        _request(tmp_path),
        case_id="case-bridge",
        backend=OMDirectRuntimeBackend(FakeOMController(_responses())),
    )
    bridge_spec = ExternalDatasetBridgeSpec(
        variables=(
            ExternalVariableBridgeSpec(
                external_name="x",
                target_name="CENTRAL",
                role="output",
                source_unit="mol",
            ),
        ),
        identity=ExternalIdentityBridgeSpec(id_from_metadata="ID"),
    )

    bridged = external_outcome_to_bridged_long_dataframe(outcome, bridge_spec)

    assert list(bridged["VAR"].unique()) == ["CENTRAL"]
    assert list(bridged["VALUE"]) == [1.0, 2.0, 3.0]

    metric_table = compute_external_metric_table(
        bridged,
        ExternalTimeSeriesAnalysisSpec(metrics=(ExternalMetricSpec("final_value"),)),
    )
    assert metric_table.loc[0, "VALUE"] == 3.0
    assert metric_table.loc[0, "UNIT"] == "mol"
