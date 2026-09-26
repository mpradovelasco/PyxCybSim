"""Bounded, unflagged candidate validation while Book Phase 8 is paused.

Run with run_monitored.py. Uses live CybSim sources and the existing public
Direct OM request/backend/outcome route. Never changes models or runtime policy.
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from core.models_mo.config import cybsim_package_mo
from core.models_mo.om_runtime import (
    OMDirectRuntimeBackend, OMRuntimeError, OMSimulationRequest,
    OMVariableRequest, run_om_external,
)
from core.models_mo.om_session import OMSessionConfig, OMSessionController


CANDIDATES = {
    "minimal": {
        "frame": "MinimalFrame", "model": "MinimalModel",
        "stop": 3600, "intervals": 120,
        "variables": (("source.drugRate[1]", "source_rate"),
                      ("region.m[lvchems.Drug]", "region_mass"),
                      ("region.so_c[lvchems.Drug]", "region_concentration")),
    },
    "bicompartment": {
        "frame": "BiCompartmentPKFrame", "model": "BiCompartmentPK",
        "stop": 86400, "intervals": 144,
        "variables": (("ivSource.drugRate[1]", "source_rate"),
                      ("central.so_c[lvchems.Drug]", "central_concentration"),
                      ("peripheral.so_c[lvchems.Drug]", "peripheral_concentration")),
    },
}


def plain(value):
    """Serialize immutable diagnostic mappings without deepcopy/pickling."""
    if is_dataclass(value):
        return {field.name: plain(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, Mapping):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(item) for item in value]
    return value


def main() -> int:
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("candidate", choices=CANDIDATES)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    config = CANDIDATES[args.candidate]
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    package = cybsim_package_mo().resolve()
    source = package.parent / "UseCases" / "Tutorial" / "Foundations" / (config["frame"] + ".mo")
    model = f"CybSim.UseCases.Tutorial.Foundations.{config['frame']}.{config['model']}"
    report = {
        "status": "FAILED", "classification": "real-runtime candidate probe, no publication",
        "model": model, "source": str(source),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "compiler_options_requested": [], "parameter_overrides": {},
        "simulation_options": {}, "time_unit": "s",
        "stop_time": config["stop"], "number_of_intervals": config["intervals"],
        "variable_mapping": config["variables"],
    }
    controller = OMSessionController.create_real(config=OMSessionConfig(cybsim_package=package))
    try:
        report["compiler_version"] = controller.send("getVersion()").parsed_value
        report["compiler_options_observed"] = controller.send("getCommandLineOptions()").parsed_value
        request = OMSimulationRequest(
            model_class=model,
            variables=tuple(OMVariableRequest(name=name, alias=alias, required=True,
                                             unit_source="unknown")
                            for name, alias in config["variables"]),
            start_time=0, stop_time=config["stop"], number_of_intervals=config["intervals"],
            time_unit="s", use_modelica_default_units=False,
            cybsim_package=package, working_directory=output / "work",
            result_prefix=args.candidate, query_variable_metadata=False,
        )
        print(f"SIMULATING={model}", flush=True)
        outcome = run_om_external(request, backend=OMDirectRuntimeBackend(controller=controller))
        report["outcome_type"] = type(outcome).__name__
        report["outcome_success"] = outcome.success
        report["time"] = list(outcome.t)
        report["values"] = dict(outcome.values)
        report["provenance"] = dict(outcome.provenance)
        report["diagnostics"] = plain(outcome.diagnostics)
        finite = all(np.isfinite(values).all() for values in outcome.values.values())
        report["all_values_finite"] = bool(finite)
        result = Path(outcome.provenance["result_file"])
        report["result_file_exists"] = result.is_file()
        report["status"] = "PASSED" if outcome.success and finite and result.is_file() else "INVALID_RESULT"
    except OMRuntimeError as exc:
        report["error"] = str(exc)
        report["diagnostics"] = plain(exc.diagnostics)
    finally:
        controller.close()
        init_metadata = []
        for path in (output / "work").glob("*_init.xml"):
            root = ET.parse(path).getroot()
            init_metadata.append({
                "path": str(path),
                "default_experiment": dict(root.find("DefaultExperiment").attrib),
                "variables": [{**node.attrib, "type_attributes": [child.attrib for child in node]}
                              for node in root.findall(".//ScalarVariable")],
            })
        report["generated_initialization_metadata"] = init_metadata
        (output / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        print(f"STATUS={report['status']}", flush=True)
        print(f"REPORT={output / 'report.json'}", flush=True)
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
