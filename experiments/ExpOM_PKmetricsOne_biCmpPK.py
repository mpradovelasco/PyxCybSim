"""ExpOM_PKmetricsOne_biCmpPK

Single-run OpenModelica experiment corresponding to `experiments/JupyterOMTest1.ipynb`.

This script demonstrates the new scenario/engine structure for OpenModelica
without running a parameter sweep (per project instructions).

Prerequisites
-------------
1) You must have OpenModelica + OMPython working in your environment.
2) You must set an environment variable pointing to your CybSim library root:

   CYBSIM_ROOT=/path/to/CybSim_ROOT/package

   where the file `${CYBSIM_ROOT}/package.mo` exists.

Usage
-----
python experiments/ExpOM_PKmetricsOne_biCmpPK.py

Outputs
-------
- Prints the keys extracted from the MAT file.
- Saves a small CSV with sampled outputs.

Notes
-----
The MAT reader is model-dependent. By default, the OpenModelica engine
assumes MAT variable names match `SamplingSpec.observables`. If your OM model
uses different names, set `output_vars` and/or add a custom reader.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from scenarios import DoseRegimen, DoseEvent, SamplingSpec, recommended_sampling_single_dose
from scenarios.designs import CaseSpec
from scenarios.run import run_case
from scenarios.collect import to_wide_dataframe, save_csv


@dataclass(frozen=True)
class OM_PKmetricsOne_Adapter:
    """Minimal Modelica adapter for the OpenModelica engine.

    Edit `output_var_map` if the MAT variable names differ from the observable keys.
    """

    name: str = "OM_PKmetricsOne.biCmpPK"
    modelica_class: str = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"
    output_var_map: dict[str, str] = None  # type: ignore

    def __post_init__(self):
        # Provide a default identity mapping when None (dataclass is frozen).
        if self.output_var_map is None:
            object.__setattr__(self, "output_var_map", {})

    def default_observables(self) -> tuple[str, ...]:
        return ("D_c", "D_p", "DR_c")

    def validate_observables(self, keys) -> None:
        allowed = set(self.default_observables())
        bad = [k for k in keys if k not in allowed]
        if bad:
            raise ValueError(f"Unsupported observables for {self.name}: {bad}")


def main() -> None:
    adapter = OM_PKmetricsOne_Adapter(
        # If your MAT variable names differ from the observable keys, set a map here.
        # Example: {"D_c": "C_D_c", "D_p": "C_D_p", "DR_c": "C_DR_c"}
        output_var_map={},
    )

    # Single bolus example (route string must match your model meaning)
    regimen = DoseRegimen.single_bolus(amount=150.0, route="EV", time=0.0)

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    t_sample = recommended_sampling_single_dose(t_end_h=t_end_h)
    sampling = SamplingSpec.from_iterable(t_sample, observables=("D_c", "D_p", "DR_c"))

    case = CaseSpec(case_id="om_single", params={"ka": 0.31})

    outdir = Path("experiments") / "out_om_single"
    outdir.mkdir(parents=True, exist_ok=True)

    r = run_case(
        case,
        engine="openmodelica",
        adapter=adapter,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        engine_options={
            "workdir": str(outdir),
            "override": {"ka": 0.31},
            # Use env var CYBSIM_ROOT or pass "cybsim_root" here.
        },
    )

    df = to_wide_dataframe([r])
    save_csv(df, str(outdir / "om_single_wide.csv"))
    print(df.head())


if __name__ == "__main__":
    main()
