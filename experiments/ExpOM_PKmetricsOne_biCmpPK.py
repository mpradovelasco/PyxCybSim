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

from pathlib import Path

from scenarios import DoseRegimen, DoseEvent, SamplingSpec, recommended_sampling_single_dose
from scenarios.designs import CaseSpec
from scenarios.run import run_case
from scenarios.collect import to_wide_dataframe, save_csv


def main() -> None:
    model = "CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK"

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
        model=model,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        engine_options={
            "workdir": str(outdir),
            "override": {"ka": 0.31},
            # If your MAT variable names are not exactly D_c/D_p/DR_c, adapt here
            "output_vars": ["time", "D_c", "D_p", "DR_c"],
        },
    )

    df = to_wide_dataframe([r])
    save_csv(df, str(outdir / "om_single_wide.csv"))
    print(df.head())


if __name__ == "__main__":
    main()
