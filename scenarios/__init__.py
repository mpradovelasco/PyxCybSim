# scenarios/__init__.py

# API pública mínima (reexport opcional)
from .datasets import make_ev_dataset, make_iv_dataset, dataset_to_dataframe, generate_and_save_ev_datasets
from .montecarlo import random_metzler_stable

# Orchestration helpers (batch simulation)
from .engines import (
    SimulationManager,
    SimSpec,
    SimJob,
    SimResult,
    SimulationManagerNL,
    SimSpecNL,
    SimJobNL,
    SimResultNL,
)

# Sweep specs (grid / Monte Carlo)
from .sweeps import GridSweep, MonteCarloSweep

__all__ = [
    'make_ev_dataset',
    'make_iv_dataset',
    'dataset_to_dataframe',
    'generate_and_save_ev_datasets',
    'random_metzler_stable',

    'SimulationManager',
    'SimSpec',
    'SimJob',
    'SimResult',
    'SimulationManagerNL',
    'SimSpecNL',
    'SimJobNL',
    'SimResultNL',

    'GridSweep',
    'MonteCarloSweep',
]
