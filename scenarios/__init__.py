# scenarios/__init__.py

# API pública mínima (reexport opcional)
from .datasets import make_ev_dataset, make_iv_dataset, dataset_to_dataframe, generate_and_save_ev_datasets
__all__ = ["make_ev_dataset", "make_iv_dataset", "dataset_to_dataframe", "generate_and_save_ev_datasets"]

from .montecarlo import random_metzler_stable
__all__.append("random_metzler_stable")

# Orchestration helpers (batch simulation)
from .engines import SimulationManager, SimSpec, SimJob, SimResult
__all__ += ["SimulationManager", "SimSpec", "SimJob", "SimResult"]

