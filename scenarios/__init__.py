# scenarios/__init__.py

# API pública mínima (reexport opcional)
"""scenarios package.

Legacy API (datasets.py) is kept for backward compatibility.
New experiment orchestration API is exposed via:
  - protocols, designs, run, collect, plots
"""

from .datasets import make_ev_dataset, make_iv_dataset, dataset_to_dataframe, generate_and_save_ev_datasets
from .montecarlo import random_metzler_stable

from .protocols import DoseEvent, DoseRegimen, SamplingSpec, make_time_grid, recommended_sampling_single_dose
from .designs import CaseSpec, sweep_around_center, grid_design, one_at_a_time_design, mc_design
from .run import ResultCase, run_case, run_many
from .collect import (
    to_wide_dataframe,
    to_long_dataframe,
    to_pkmetrics_payload,
    to_pknca_frames,
    save_csv,
    save_excel,
    save_mat,
)

__all__ = [
    # legacy
    "make_ev_dataset",
    "make_iv_dataset",
    "dataset_to_dataframe",
    "generate_and_save_ev_datasets",
    "random_metzler_stable",
    # new API
    "DoseEvent",
    "DoseRegimen",
    "SamplingSpec",
    "make_time_grid",
    "recommended_sampling_single_dose",
    "CaseSpec",
    "sweep_around_center",
    "grid_design",
    "one_at_a_time_design",
    "mc_design",
    "ResultCase",
    "run_case",
    "run_many",
    "to_wide_dataframe",
    "to_long_dataframe",
    "to_pkmetrics_payload",
    "to_pknca_frames",
    "save_csv",
    "save_excel",
    "save_mat",
]

