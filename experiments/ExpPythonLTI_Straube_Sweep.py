"""ExpPythonLTI_Straube_Sweep

LTI surrogate experiments based on `experiments/Vdis_flipflopLTIStraube.ipynb`.

This script provides:
1) Single simulation (EV and IV)
2) Deterministic parameter sweeps (EV and IV)
3) Analytic (no simulation) sweep for Vss/Vz/flip-flop (LTI only)

Design choices
--------------
The instruction "grid of 10 values for each parameter" is implemented as:
  - one-at-a-time sweeps for time-profiles
  - 2D grids for requested pairs (ka-KeDR, ka-Rb, ka-Q for EV)
  - a 3D grid (10^3 = 1000 points) for (ka,Rb,KeDR)

This avoids the full 10^6 cartesian product.

Outputs
-------
Creates an output folder under experiments/out_lti_sweep_* containing:
  - datasets: wide.csv, long.csv, pknca_conc.csv, pknca_dose.csv, results.mat
  - figures: PNG files

You can edit the configuration section at the top to change scenarios.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Tuple
import numpy as np
import matplotlib.pyplot as plt

from ownSetting.units import ureg
from models_py.models.straube_tmdd import StraubeTMDDAdapter
from scenarios import (
    DoseRegimen,
    SamplingSpec,
    recommended_sampling_single_dose,
    run_many,
    to_wide_dataframe,
    to_long_dataframe,
    to_pknca_frames,
    save_csv,
    save_excel,
    save_mat,
)
from scenarios.designs import CaseSpec, one_at_a_time_design, sweep_around_center, grid_design
from scenarios.plots import heatmap_with_contours, colored_time_profiles, scatter3d, surface3d


ADAPTER = StraubeTMDDAdapter()


def _make_sampling(t_end_h: float) -> SamplingSpec:
    # More points early, more sparse late
    t = recommended_sampling_single_dose(t_end_h=t_end_h, early_dense_h=24.0, n_early=14, n_late=18)
    return SamplingSpec.from_iterable(t, observables=("D_c", "D_p", "DR_c"))


def _baseline_params_straube_lti() -> Dict:
    # From Vdis_flipflopLTIStraube.ipynb
    return {
        "kon": 1.01 / ureg.nM / ureg.d,
        "koff": 1.98 / ureg.d,
        "keD": 0.10 / ureg.d,
        "keDR": 0.167 / ureg.d,
        "Rb": 1.1 * ureg.nM,
        "Q": 4.3 * ureg.L / ureg.d,
        "Vc": 1.34 * ureg.L,
        "Vp": 4.41 * ureg.L,
        "ka": 0.31 / ureg.d,
        "F": 0.62,
        "MWD": 149000.0 * ureg.g / ureg.mol,
        "MWR": 190000.0 * ureg.g / ureg.mol,
    }


def _single_run(outdir: Path, *, route: str) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_lti()
    case = CaseSpec(case_id=f"single_{route}", params=base)

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)

    regimen = DoseRegimen.single_bolus(amount=150.0, route=route, time=0.0)
    results = run_many(
        [case],
        engine="python_lti",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=False,
        engine_options={"route": route, "method": "zoh"},
    )
    wide = to_wide_dataframe(results)
    long = to_long_dataframe(results)
    conc_pknca, dose_pknca = to_pknca_frames(results, regimen=regimen, conc_observables=("D_c",))

    save_csv(wide, str(outdir / "wide.csv"))
    save_csv(long, str(outdir / "long.csv"))
    save_csv(conc_pknca, str(outdir / "pknca_conc.csv"))
    save_csv(dose_pknca, str(outdir / "pknca_dose.csv"))
    save_excel(path=str(outdir / "datasets.xlsx"), wide=wide, long=long, conc_pknca=conc_pknca, dose_pknca=dose_pknca)
    save_mat(path=str(outdir / "results.mat"), results=results)


def _single_run_callable_u(outdir: Path) -> None:
    """Single run with a general user-defined input u(t) (callable).

    This uses the *non-depot* LTI model and injects an external rate directly,
    so it can be compared against the EV (depot) case.

    The chosen test input is a simple exponential:
        u(t) = dose * ka_eff * exp(-ka_eff * t)
    with ka_eff = ka * F, so that \int_0^\infty u(t) dt = dose.
    """
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_lti()
    case = CaseSpec(case_id="single_GEN_u", params=base)

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)

    # Empty regimen: all dosing is encoded in u(t)
    regimen = DoseRegimen([])

    dose_mg = 150.0
    ka_per_h = float((base["ka"] * base["F"]).to(1 / ureg.h).magnitude)

    def u(t_h: float) -> np.ndarray:
        return np.array([dose_mg * ka_per_h * np.exp(-ka_per_h * float(t_h))], dtype=float)

    results = run_many(
        [case],
        engine="python_lti",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=False,
        engine_options={"u": u, "method": "zoh"},
    )
    wide = to_wide_dataframe(results)
    long = to_long_dataframe(results)
    conc_pknca, dose_pknca = to_pknca_frames(results, regimen=DoseRegimen.single_bolus(amount=dose_mg, route="IV", time=0.0), conc_observables=("D_c",))

    save_csv(wide, str(outdir / "wide.csv"))
    save_csv(long, str(outdir / "long.csv"))
    save_csv(conc_pknca, str(outdir / "pknca_conc.csv"))
    save_csv(dose_pknca, str(outdir / "pknca_dose.csv"))
    save_excel(path=str(outdir / "datasets.xlsx"), wide=wide, long=long, conc_pknca=conc_pknca, dose_pknca=dose_pknca)
    save_mat(path=str(outdir / "results.mat"), results=results)


def _sweep_ev(outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_lti()

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)
    regimen = DoseRegimen.single_bolus(amount=150.0, route="EV", time=0.0)

    keys = ["ka", "F", "Rb", "keDR", "Q", "kon"]
    sweep_spec = sweep_around_center(base, keys, rel_span=0.10, n=10)

    # 2D grids for requested pairs (EV)
    grid_pairs = [("ka", "keDR"), ("ka", "Rb"), ("ka", "Q")]

    figs_dir = outdir / "figures"
    figs_dir.mkdir(exist_ok=True)

    # Heatmaps on requested pairs using analytic metrics (fast)
    for xk, yk in grid_pairs:
        X = sweep_spec[xk]
        Y = sweep_spec[yk]
        cases = grid_design(base, {xk: X, yk: Y}, id_prefix=f"grid_{xk}_{yk}")
        res = run_many(
            cases,
            engine="python_lti",
            adapter=ADAPTER,
            regimen=regimen,
            sampling=sampling,
            t_end_h=t_end_h,
            dt_h=dt_h,
            parallel=True,
            engine_options={"route": "EV", "method": "zoh"},
        )
        # reshape metrics into (len(Y), len(X))
        Z = np.array([r.metrics["Vz_over_Vss"] for r in res], dtype=float).reshape(len(Y), len(X))
        mask = np.array([r.metrics["flipflop"] for r in res], dtype=bool).reshape(len(Y), len(X))
        fig = heatmap_with_contours(
            X=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in X]),
            Y=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in Y]),
            Z=Z,
            mask=mask,
            xlabel=xk,
            ylabel=yk,
            title=f"Vz/Vss heatmap ({xk} vs {yk}) [EV]",
            contour_levels=[0.5, 0.8, 1.0, 1.2, 1.5],
        )
        fig.savefig(figs_dir / f"heatmap_VzVss_{xk}_{yk}_EV.png", dpi=160)
        plt.close(fig)

        # Save datasets for this grid
        wide = to_wide_dataframe(res)
        long = to_long_dataframe(res)
        save_csv(wide, str(outdir / f"wide_grid_{xk}_{yk}.csv"))
        save_csv(long, str(outdir / f"long_grid_{xk}_{yk}.csv"))

    # 3D scatter for (ka,Rb,keDR) using analytic Vz/Vss
    X = sweep_spec["ka"]
    Y = sweep_spec["Rb"]
    Zp = sweep_spec["keDR"]
    cases_3d = grid_design(base, {"ka": X, "Rb": Y, "keDR": Zp}, id_prefix="grid_ka_Rb_keDR")
    res3 = run_many(
        cases_3d,
        engine="python_lti",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "EV", "method": "zoh"},
    )
    ka_vals = np.array([float(r.params["ka"].magnitude) for r in res3])
    rb_vals = np.array([float(r.params["Rb"].magnitude) for r in res3])
    kedr_vals = np.array([float(r.params["keDR"].magnitude) for r in res3])
    vzvss = np.array([float(r.metrics["Vz_over_Vss"]) for r in res3])
    fig3 = scatter3d(
        x=ka_vals,
        y=rb_vals,
        z=kedr_vals,
        c=vzvss,
        xlabel="ka",
        ylabel="Rb",
        zlabel="keDR",
        title="Vz/Vss colored scatter (ka,Rb,keDR) [EV]",
    )
    fig3.savefig(figs_dir / "scatter3d_VzVss_ka_Rb_keDR_EV.png", dpi=160)
    plt.close(fig3)

    # One-at-a-time time profiles colored by parameter value
    for varied in keys:
        cases = one_at_a_time_design(base, {varied: sweep_spec[varied]}, id_prefix=f"oat_{varied}")
        res = run_many(
            cases,
            engine="python_lti",
            adapter=ADAPTER,
            regimen=regimen,
            sampling=sampling,
            t_end_h=t_end_h,
            dt_h=dt_h,
            parallel=True,
            engine_options={"route": "EV", "method": "zoh"},
        )
        t_s = res[0].t_sample_h
        color_vals = np.array([float(r.params[varied].magnitude) if hasattr(r.params[varied], "to") else float(r.params[varied]) for r in res])
        for obs in ("D_c", "D_p", "DR_c"):
            Ymat = np.vstack([r.y[obs] for r in res])
            fig = colored_time_profiles(
                t_h=t_s,
                Y=Ymat,
                color_values=color_vals,
                xlabel="time (h)",
                ylabel=f"{obs}",
                title=f"{obs} profiles colored by {varied} [EV]",
            )
            fig.savefig(figs_dir / f"profiles_{obs}_color_{varied}_EV.png", dpi=160)
            plt.close(fig)

    # Global datasets for the one-at-a-time sweep (for downstream)
    all_cases = one_at_a_time_design(base, {k: sweep_spec[k] for k in keys}, id_prefix="oat_all")
    all_res = run_many(
        all_cases,
        engine="python_lti",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "EV", "method": "zoh"},
    )
    wide = to_wide_dataframe(all_res)
    long = to_long_dataframe(all_res)
    conc_pknca, dose_pknca = to_pknca_frames(all_res, regimen=regimen, conc_observables=("D_c",))
    save_csv(wide, str(outdir / "wide_oat_EV.csv"))
    save_csv(long, str(outdir / "long_oat_EV.csv"))
    save_csv(conc_pknca, str(outdir / "pknca_conc_oat_EV.csv"))
    save_csv(dose_pknca, str(outdir / "pknca_dose_oat_EV.csv"))
    save_excel(path=str(outdir / "datasets_oat_EV.xlsx"), wide=wide, long=long, conc_pknca=conc_pknca, dose_pknca=dose_pknca)
    save_mat(path=str(outdir / "results_oat_EV.mat"), results=all_res)


def _sweep_iv(outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_lti()

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)
    regimen = DoseRegimen.single_bolus(amount=150.0, route="IV", time=0.0)

    # IV excludes ka and F; replace ka-based plots with kon
    keys = ["Rb", "keDR", "Q", "kon"]
    sweep_spec = sweep_around_center(base, keys, rel_span=0.10, n=10)

    grid_pairs = [("kon", "keDR"), ("kon", "Rb"), ("kon", "Q")]
    figs_dir = outdir / "figures"
    figs_dir.mkdir(exist_ok=True)

    for xk, yk in grid_pairs:
        X = sweep_spec[xk]
        Y = sweep_spec[yk]
        cases = grid_design(base, {xk: X, yk: Y}, id_prefix=f"grid_{xk}_{yk}")
        res = run_many(
            cases,
            engine="python_lti",
            adapter=ADAPTER,
            regimen=regimen,
            sampling=sampling,
            t_end_h=t_end_h,
            dt_h=dt_h,
            parallel=True,
            engine_options={"route": "IV", "method": "zoh"},
        )
        Z = np.array([r.metrics["Vz_over_Vss"] for r in res], dtype=float).reshape(len(Y), len(X))
        fig = heatmap_with_contours(
            X=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in X]),
            Y=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in Y]),
            Z=Z,
            mask=None,
            xlabel=xk,
            ylabel=yk,
            title=f"Vz/Vss heatmap ({xk} vs {yk}) [IV]",
            contour_levels=[0.5, 0.8, 1.0, 1.2, 1.5],
        )
        fig.savefig(figs_dir / f"heatmap_VzVss_{xk}_{yk}_IV.png", dpi=160)
        plt.close(fig)

    # One-at-a-time profiles
    for varied in keys:
        cases = one_at_a_time_design(base, {varied: sweep_spec[varied]}, id_prefix=f"oat_{varied}")
        res = run_many(
            cases,
            engine="python_lti",
            adapter=ADAPTER,
            regimen=regimen,
            sampling=sampling,
            t_end_h=t_end_h,
            dt_h=dt_h,
            parallel=True,
            engine_options={"route": "IV", "method": "zoh"},
        )
        t_s = res[0].t_sample_h
        color_vals = np.array([float(r.params[varied].magnitude) if hasattr(r.params[varied], "to") else float(r.params[varied]) for r in res])
        for obs in ("D_c", "D_p", "DR_c"):
            Ymat = np.vstack([r.y[obs] for r in res])
            fig = colored_time_profiles(
                t_h=t_s,
                Y=Ymat,
                color_values=color_vals,
                xlabel="time (h)",
                ylabel=f"{obs}",
                title=f"{obs} profiles colored by {varied} [IV]",
            )
            fig.savefig(figs_dir / f"profiles_{obs}_color_{varied}_IV.png", dpi=160)
            plt.close(fig)

    all_cases = one_at_a_time_design(base, {k: sweep_spec[k] for k in keys}, id_prefix="oat_all")
    all_res = run_many(
        all_cases,
        engine="python_lti",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "IV", "method": "zoh"},
    )
    wide = to_wide_dataframe(all_res)
    long = to_long_dataframe(all_res)
    conc_pknca, dose_pknca = to_pknca_frames(all_res, regimen=regimen, conc_observables=("D_c",))
    save_csv(wide, str(outdir / "wide_oat_IV.csv"))
    save_csv(long, str(outdir / "long_oat_IV.csv"))
    save_csv(conc_pknca, str(outdir / "pknca_conc_oat_IV.csv"))
    save_csv(dose_pknca, str(outdir / "pknca_dose_oat_IV.csv"))
    save_excel(path=str(outdir / "datasets_oat_IV.xlsx"), wide=wide, long=long, conc_pknca=conc_pknca, dose_pknca=dose_pknca)
    save_mat(path=str(outdir / "results_oat_IV.mat"), results=all_res)


def main() -> None:
    root = Path("experiments")
    _single_run(root / "out_lti_single_EV", route="EV")
    _single_run(root / "out_lti_single_IV", route="IV")
    _single_run_callable_u(root / "out_lti_single_GEN_u")
    _sweep_ev(root / "out_lti_sweep_EV")
    _sweep_iv(root / "out_lti_sweep_IV")
    print("Done. Check experiments/out_lti_* folders.")


if __name__ == "__main__":
    main()
