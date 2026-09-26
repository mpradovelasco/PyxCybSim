"""Bounded real-runtime compiler/override probe; never a publication generator.

Run through run_monitored.py. Compiler flags are explicit session-local inputs,
not changes to PyxCybSim defaults. Each run requires a fresh output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from core.models_mo.config import cybsim_package_mo
from core.models_mo.om_external_runner import run_om_external_batch
from core.models_mo.om_model_knowledge import BICMPK_MODELICA_CLASS
from core.models_mo.om_runtime import OMDirectRuntimeBackend
from core.models_mo.om_session import OMSessionConfig, OMSessionController
from experiments.tutorial.direct_om_bicmpk_dose_override_demo import build_cases


def main() -> int:
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--omc-flag", action="append", default=[])
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    package = cybsim_package_mo().resolve()
    source = package.parent / "Test" / "PKmetricsOne.mo"
    report = {
        "classification": "real-runtime diagnostic; not book evidence",
        "model_class": BICMPK_MODELICA_CLASS,
        "package": str(package),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "compiler_options": args.omc_flag,
        "time_unit": "s", "start_time": 0, "stop_time": 86400,
        "number_of_intervals": 100,
        "output_variable": "central.c[lvchems.MD]",
        "output_unit": "unknown; no inference from variable name",
        "status": "FAILED",
    }
    controller = OMSessionController.create_real(
        config=OMSessionConfig(cybsim_package=package)
    )
    try:
        report["compiler_version"] = controller.send("getVersion()").parsed_value
        for flag in args.omc_flag:
            if '"' in flag or "\\" in flag or "\n" in flag:
                raise ValueError("Unsupported quoting in diagnostic compiler option")
            accepted = controller.send(f'setCommandLineOptions("{flag}")')
            if accepted.parsed_value is not True:
                raise RuntimeError(f"Compiler option rejected: {flag}")
        print("RUNNING_REAL_BATCH", flush=True)
        batch = run_om_external_batch(
            build_cases(cybsim_package=package,
                        output_variable="central.c[lvchems.MD]",
                        requested_output_available=False),
            backend=OMDirectRuntimeBackend(controller=controller),
            batch_id="bicmpk_compiler_diagnostic",
            working_directory_root=output / "work",
        )
        report["batch_ok"] = batch.ok
        report["failures"] = [str(item) for item in batch.failed_cases]
        report["rejected_override_warnings"] = [
            {"log": str(path), "message": line}
            for path in (output / "work").rglob("*.log")
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if "not possible to override" in line
        ]
        report["outcomes"] = [
            {"t": list(item.t), "values": dict(item.values),
             "provenance": dict(item.provenance)} for item in batch.outcomes
        ]
        if batch.ok and len(batch.outcomes) == 2:
            first, second = batch.outcomes
            a = np.asarray(first.values["central_MD"], dtype=float)
            b = np.asarray(second.values["central_MD"], dtype=float)
            report["same_time_grid"] = bool(np.array_equal(first.t, second.t))
            report["max_abs_difference"] = float(np.max(np.abs(b - a)))
            report["max_abs_error_vs_double"] = float(np.max(np.abs(b - 2*a)))
            report["peaks"] = [float(a.max()), float(b.max())]
            valid = (report["same_time_grid"] and np.isfinite(a).all()
                     and np.isfinite(b).all() and a.max() > 0
                     and report["max_abs_difference"] > 0
                     and not report["rejected_override_warnings"])
            report["status"] = "REAL_EXECUTION_DIFFERENT_CURVES" if valid else "OVERRIDE_NOT_DEMONSTRATED"
    finally:
        controller.close()
        (output / "report.json").write_text(
            json.dumps(report, indent=2, default=str), encoding="utf-8"
        )
        print(f"STATUS={report['status']}", flush=True)
        print(f"REPORT={output / 'report.json'}", flush=True)
    return 0 if report["status"] == "REAL_EXECUTION_DIFFERENT_CURVES" else 1


if __name__ == "__main__":
    raise SystemExit(main())
