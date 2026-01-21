"""ExpPythonNL_Straube_MonteCarlo

Monte Carlo validation example for the nonlinear Straube TMDD model.

Distributions
-------------
Normal(mean=c, sd=0.1*c) for each parameter (derived from the +/-10% sweep interval).

Outputs
-------
Creates experiments/out_nl_mc with wide.csv, pknca_conc.csv, pknca_dose.csv and results.mat.
"""

from __future__ import annotations

from pathlib import Path

from ownSetting.units import ureg

from models_py.models.straube_tmdd import StraubeTMDDAdapter

from scenarios import (
    DoseRegimen,
    SamplingSpec,
    recommended_sampling_single_dose,
    run_many,
    to_wide_dataframe,
    to_pknca_frames,
    save_csv,
    save_mat,
)
from scenarios.designs import mc_design


ADAPTER = StraubeTMDDAdapter()


def _baseline() -> dict:
    return {
        "kon": 1.01 / ureg.nM / ureg.d,
        "koff": 1.98 / ureg.d,
        "keD": 0.10 / ureg.d,
        "keDR": 0.167 / ureg.d,
        "keR": 0.90 / ureg.d,
        "ksyn": 0.99 * ureg.nM / ureg.d,
        "Rb": 1.1 * ureg.nM,
        "Q": 4.3 * ureg.L / ureg.d,
        "Vc": 1.34 * ureg.L,
        "Vp": 4.41 * ureg.L,
        "ka": 0.31 / ureg.d,
        "F": 0.42,
    }


def main() -> None:
    outdir = Path("experiments") / "out_nl_mc"
    outdir.mkdir(parents=True, exist_ok=True)

    base = _baseline()
    keys = ["ka", "F", "Rb", "keDR", "Q", "kon"]

    dist = {}
    for k in keys:
        c = base[k]
        if hasattr(c, "to"):
            dist[k] = {"mean": c, "sd": 0.1 * c}
        else:
            dist[k] = {"mean": float(c), "sd": 0.1 * float(c)}

    cases = mc_design(base, dist, n=50, seed=123, id_prefix="mc")

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = SamplingSpec.from_iterable(recommended_sampling_single_dose(t_end_h=t_end_h), observables=("D_c", "D_p", "DR_c", "R_c"))
    regimen = DoseRegimen.single_bolus(amount=150.0, route="EV", time=0.0)

    res = run_many(
        cases,
        engine="python_nl",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "EV"},
    )

    wide = to_wide_dataframe(res)
    save_csv(wide, str(outdir / "wide.csv"))
    conc, dose = to_pknca_frames(res, regimen=regimen, conc_observables=("D_c",))
    save_csv(conc, str(outdir / "pknca_conc.csv"))
    save_csv(dose, str(outdir / "pknca_dose.csv"))
    save_mat(path=str(outdir / "results.mat"), results=res)

    print(wide[["case_id", "m_Vss", "m_Vz", "m_Vz_over_Vss", "m_flipflop"]].head())


if __name__ == "__main__":
    main()
