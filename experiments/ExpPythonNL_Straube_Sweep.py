"""ExpPythonNL_Straube_Sweep

Nonlinear Straube TMDD experiments based on `experiments/Vdis_flipflopStraube.ipynb`.

This script provides:
1) Single simulation (EV and IV)
2) Deterministic parameter sweeps (EV and IV)
3) Diagnostic plots (time profiles, 2D heatmaps, 3D plots)
4) Dataset export in wide/long/PKNCA formats + MAT.

Important
---------
Vz/Vss in this script comes from an NCA-like proxy implemented in
`scenarios.engines.python_nl`.
For final metrics, use PKNCA on exported data.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict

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
    t = recommended_sampling_single_dose(t_end_h=t_end_h, early_dense_h=24.0, n_early=14, n_late=18)
    # nonlinear outputs include IgE
    return SamplingSpec.from_iterable(t, observables=("D_c", "D_p", "DR_c", "R_c"))


def _baseline_params_straube_nl() -> Dict:
    # From Vdis_flipflopStraube.ipynb (F is hard-coded in notebook as 0.42)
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
        "MWD": 149000.0 * ureg.g / ureg.mol,
        "MWR": 190000.0 * ureg.g / ureg.mol,
    }


def _single_run(outdir: Path, *, route: str) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_nl()
    case = CaseSpec(case_id=f"single_{route}", params=base)

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)
    regimen = DoseRegimen.single_bolus(amount=150.0, route=route, time=0.0)

    res = run_many(
        [case],
        engine="python_nl",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=False,
        engine_options={"route": route},
    )

    wide = to_wide_dataframe(res)
    long = to_long_dataframe(res)
    conc_pknca, dose_pknca = to_pknca_frames(res, regimen=regimen, conc_observables=("D_c",))
    save_csv(wide, str(outdir / "wide.csv"))
    save_csv(long, str(outdir / "long.csv"))
    save_csv(conc_pknca, str(outdir / "pknca_conc.csv"))
    save_csv(dose_pknca, str(outdir / "pknca_dose.csv"))
    save_excel(path=str(outdir / "datasets.xlsx"), wide=wide, long=long, conc_pknca=conc_pknca, dose_pknca=dose_pknca)
    save_mat(path=str(outdir / "results.mat"), results=res)


def _single_run_callable_u(outdir: Path) -> None:
    """Single run with a general user-defined input u(t) (callable).

    Uses the *non-depot* NL model and injects an external molar rate directly
    through the engine wrapper: x' = f(x,t) + B u(t).

    Test input is exponential (molar) with ka_eff=ka*F:
        u(t) = dose_mg * ka_eff * exp(-ka_eff t) * (mol/mg)
    so that \int_0^\infty u(t)dt equals the initial dose in mol.
    """
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_nl()
    case = CaseSpec(case_id="single_GEN_u", params=base)

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)

    # Empty regimen: all dosing is encoded in u(t)
    regimen = DoseRegimen([])

    dose_mg = 150.0
    ka_eff_h = float((base["ka"] * base["F"]).to(1 / ureg.h).magnitude)
    MWD_g_per_mol = float(base["MWD"].to(ureg.g / ureg.mol).magnitude)
    mol_per_mg = 1.0 / (MWD_g_per_mol * 1000.0)

    def u(t_h: float) -> np.ndarray:
        rate_mg_per_h = dose_mg * ka_eff_h * np.exp(-ka_eff_h * float(t_h))
        return np.array([rate_mg_per_h * mol_per_mg], dtype=float)

    # IV (non-depot) Straube NL state is (MD, MR, MDR, MDP) in mol.
    B = np.array([1.0, 0.0, 0.0, 0.0], dtype=float)

    res = run_many(
        [case],
        engine="python_nl",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=False,
        engine_options={"u": u, "B": B, "dose_mg": dose_mg},
    )

    wide = to_wide_dataframe(res)
    long = to_long_dataframe(res)
    # Provide a nominal dose frame for pknca export (for apples-to-apples comparison)
    conc_pknca, dose_pknca = to_pknca_frames(
        res,
        regimen=DoseRegimen.single_bolus(amount=dose_mg, route="IV", time=0.0),
        conc_observables=("D_c",),
    )
    save_csv(wide, str(outdir / "wide.csv"))
    save_csv(long, str(outdir / "long.csv"))
    save_csv(conc_pknca, str(outdir / "pknca_conc.csv"))
    save_csv(dose_pknca, str(outdir / "pknca_dose.csv"))
    save_excel(path=str(outdir / "datasets.xlsx"), wide=wide, long=long, conc_pknca=conc_pknca, dose_pknca=dose_pknca)
    save_mat(path=str(outdir / "results.mat"), results=res)


def _sweep_ev(outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    base = _baseline_params_straube_nl()

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)
    regimen = DoseRegimen.single_bolus(amount=150.0, route="EV", time=0.0)

    keys = ["ka", "F", "Rb", "keDR", "Q", "kon"]
    sweep_spec = sweep_around_center(base, keys, rel_span=0.10, n=10)

    figs_dir = outdir / "figures"
    figs_dir.mkdir(exist_ok=True)

    # 2D heatmaps using proxy Vz/Vss from the engine metrics
    grid_pairs = [("ka", "keDR"), ("ka", "Rb"), ("ka", "Q")]
    for xk, yk in grid_pairs:
        X = sweep_spec[xk]
        Y = sweep_spec[yk]
        cases = grid_design(base, {xk: X, yk: Y}, id_prefix=f"grid_{xk}_{yk}")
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
        Z = np.array([r.metrics.get("Vz_over_Vss", np.nan) for r in res], dtype=float).reshape(len(Y), len(X))
        mask = np.array([r.metrics.get("flipflop", False) for r in res], dtype=bool).reshape(len(Y), len(X))
        fig = heatmap_with_contours(
            X=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in X]),
            Y=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in Y]),
            Z=Z,
            mask=mask,
            xlabel=xk,
            ylabel=yk,
            title=f"Vz/Vss proxy heatmap ({xk} vs {yk}) [EV]",
            contour_levels=[0.5, 0.8, 1.0, 1.2, 1.5],
        )
        fig.savefig(figs_dir / f"heatmap_VzVss_{xk}_{yk}_EV.png", dpi=160)
        plt.close(fig)

    # 3D scatter (ka,Rb,keDR) colored by Vz/Vss
    X = sweep_spec["ka"]
    Y = sweep_spec["Rb"]
    Zp = sweep_spec["keDR"]
    cases_3d = grid_design(base, {"ka": X, "Rb": Y, "keDR": Zp}, id_prefix="grid_ka_Rb_keDR")
    res3 = run_many(
        cases_3d,
        engine="python_nl",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "EV"},
    )
    ka_vals = np.array([float(r.params["ka"].magnitude) for r in res3])
    rb_vals = np.array([float(r.params["Rb"].magnitude) for r in res3])
    kedr_vals = np.array([float(r.params["keDR"].magnitude) for r in res3])
    vzvss = np.array([float(r.metrics.get("Vz_over_Vss", np.nan)) for r in res3])
    fig3 = scatter3d(
        x=ka_vals,
        y=rb_vals,
        z=kedr_vals,
        c=vzvss,
        xlabel="ka",
        ylabel="Rb",
        zlabel="keDR",
        title="Vz/Vss proxy colored scatter (ka,Rb,keDR) [EV]",
    )
    fig3.savefig(figs_dir / "scatter3d_VzVss_ka_Rb_keDR_EV.png", dpi=160)
    plt.close(fig3)

    # One-at-a-time profiles colored by parameter
    for varied in keys:
        cases = one_at_a_time_design(base, {varied: sweep_spec[varied]}, id_prefix=f"oat_{varied}")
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

    # Save global datasets (OAT)
    all_cases = one_at_a_time_design(base, {k: sweep_spec[k] for k in keys}, id_prefix="oat_all")
    all_res = run_many(
        all_cases,
        engine="python_nl",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "EV"},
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
    base = _baseline_params_straube_nl()

    t_end_h = 60.0 * 24.0
    dt_h = 1.0 / 12.0
    sampling = _make_sampling(t_end_h)
    regimen = DoseRegimen.single_bolus(amount=150.0, route="IV", time=0.0)

    # IV removes ka and F, and substitutes ka-axes with kon
    keys = ["Rb", "keDR", "Q", "kon"]
    sweep_spec = sweep_around_center(base, keys, rel_span=0.10, n=10)
    figs_dir = outdir / "figures"
    figs_dir.mkdir(exist_ok=True)

    grid_pairs = [("kon", "keDR"), ("kon", "Rb"), ("kon", "Q")]
    for xk, yk in grid_pairs:
        X = sweep_spec[xk]
        Y = sweep_spec[yk]
        cases = grid_design(base, {xk: X, yk: Y}, id_prefix=f"grid_{xk}_{yk}")
        res = run_many(
            cases,
            engine="python_nl",
            adapter=ADAPTER,
            regimen=regimen,
            sampling=sampling,
            t_end_h=t_end_h,
            dt_h=dt_h,
            parallel=True,
            engine_options={"route": "IV"},
        )
        Z = np.array([r.metrics.get("Vz_over_Vss", np.nan) for r in res], dtype=float).reshape(len(Y), len(X))
        fig = heatmap_with_contours(
            X=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in X]),
            Y=np.asarray([float(v.magnitude) if hasattr(v, "to") else float(v) for v in Y]),
            Z=Z,
            mask=None,
            xlabel=xk,
            ylabel=yk,
            title=f"Vz/Vss proxy heatmap ({xk} vs {yk}) [IV]",
            contour_levels=[0.5, 0.8, 1.0, 1.2, 1.5],
        )
        fig.savefig(figs_dir / f"heatmap_VzVss_{xk}_{yk}_IV.png", dpi=160)
        plt.close(fig)

    # OAT profiles
    for varied in keys:
        cases = one_at_a_time_design(base, {varied: sweep_spec[varied]}, id_prefix=f"oat_{varied}")
        res = run_many(
            cases,
            engine="python_nl",
            adapter=ADAPTER,
            regimen=regimen,
            sampling=sampling,
            t_end_h=t_end_h,
            dt_h=dt_h,
            parallel=True,
            engine_options={"route": "IV"},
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
        engine="python_nl",
        adapter=ADAPTER,
        regimen=regimen,
        sampling=sampling,
        t_end_h=t_end_h,
        dt_h=dt_h,
        parallel=True,
        engine_options={"route": "IV"},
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
    _single_run(root / "out_nl_single_EV", route="EV")
    _single_run(root / "out_nl_single_IV", route="IV")
    _single_run_callable_u(root / "out_nl_single_GEN_u")
    _sweep_ev(root / "out_nl_sweep_EV")
    _sweep_iv(root / "out_nl_sweep_IV")
    print("Done. Check experiments/out_nl_* folders.")


if __name__ == "__main__":
    main()
