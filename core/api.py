"""Public API facade for PyxCybSim.

This module defines the first stable, user-facing import surface of the project.

Design principles
-----------------
- Re-export only symbols intended for normal external use.
- Keep internal implementation modules free to evolve.
- Prefer explicit, documented public names over wildcard exposure.

Usage
-----
Recommended import style:

    from core.api import LinModel, SimSpec, RunnerSpec, run_study

Notes
-----
- This module is a facade, not a separate implementation layer.
- Internal modules remain the source of truth.
"""

from __future__ import annotations

# ---------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------

from .ownSetting.units import (
    Q_,
    as_quantity,
    is_quantity,
    ureg,
)

# ---------------------------------------------------------------------
# Model layer
# ---------------------------------------------------------------------

from .models_py.linmodels import (
    LinMatrices,
    LinModel,
    LinSystem,
)

from .models_py.nolinmodels import (
    NonLinModel,
    NonLinSystem,
)

from .models_py.hybridmodels import (
    HybridLinNLModel,
    HybridSystem,
)

# ---------------------------------------------------------------------
# Simulation specs / jobs / results
# ---------------------------------------------------------------------

from .scenarios.engines.simulation_manager import (
    SimJob,
    SimResult,
    SimSpec,
)

from .scenarios.engines.simulation_manager_nl import (
    SimJobNL,
    SimResultNL,
    SimSpecNL,
)

from .scenarios.engines.simulation_manager_split import (
    SimJobSplit,
    SimResultSplit,
    SplitSpec,
)

# ---------------------------------------------------------------------
# Runners
# ---------------------------------------------------------------------

from .scenarios.runners import (
    FailedCase,
    ResultCase,
    RunOutcome,
    RunnerSpec,
    run_cases,
    run_plan,
)

# ---------------------------------------------------------------------
# Sweeps / plans
# ---------------------------------------------------------------------

from .scenarios.sweeps import (
    Case,
    GridNode,
    MonteCarloNode,
    SequenceNode,
    SweepPlan,
    nest,
)

# ---------------------------------------------------------------------
# Study API
# ---------------------------------------------------------------------

from .scenarios.study_api import (
    ArmSpec,
    ExecutionPolicy,
    RegimenSpec,
    StudyPlan,
    arms,
    cohort,
    expert,
    grid,
    run_study,
    sequence,
    subjects,
)

# ---------------------------------------------------------------------
# Regimen / events / input compilation options
# ---------------------------------------------------------------------

from .scenarios.dose_events import (
    DoseEvent,
    UFunctionEvent,
    ev,
)

from .scenarios.input_options import (
    InputOptions,
)

# ---------------------------------------------------------------------
# Datasets / export helpers
# ---------------------------------------------------------------------

from .scenarios.datasets import (
    DatasetDoseSpec,
    DoseSpec,
    ExportedDoseUnits,
    VarSpec,
    derive_exported_dose_units,
)

# Prefer a conservative first public dataset surface.
# Add more helpers here later once you decide they are stable.
from .scenarios.datasets import (
    outcomes_to_long_dataframe,
    to_pknca_tables,
    to_nonmem_events,
)

# ---------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------

from .metrics.moments import (
    Frel_from_auc,
    Fabs_from_auc,
    Rbar_moments,
    R_from_profiles,
    MRT_moments,
    CL_moments,
    VCLz_moments,
    Vss_moments,
    auc,
    aumc,
    moment,
)

from .metrics.ltimetrics import (
    Rbar_matrix,
    R_matrix,
    MRT_system_matrix,
    MRT_observable_matrix,
    MRT_partition_matrix,
    AUC_AUMC_impulse_matrix,
    Vss_channel_matrix,
    Vss_general_matrix,
    Vz_flipflop_matrix,
    Vz_no_flipflop_matrix,
)

# ---------------------------------------------------------------------
# R / PKNCA
# ---------------------------------------------------------------------

from .models_r.core import (
    RFunctionExecutionError,
    RIntegrationError,
    RPackageInstallationError,
    RPackageNotInstalledError,
    RPy2UnavailableError,
    RSession,
)

from .models_r.pknca_wrapper import (
    BLOQControl,
    ConcentrationColumns,
    ConcentrationTableSpec,
    DoseColumns,
    DoseTableSpec,
    IntervalSpec,
    NCARequest,
    NCAResult,
    NCAValidationError,
    PKNCAClient,
    PKNCAOptionsSpec,
    PKNCAWrapper,
    UnitsSpec,
)

__all__ = [
    "Frel_from_auc",
    "Fabs_from_auc",
    "Rbar_matrix",
    "R_matrix",
    "Rbar_moments",
    "R_from_profiles",
    # Units
    "Q_",
    "as_quantity",
    "is_quantity",
    "ureg",

    # Models
    "LinMatrices",
    "LinModel",
    "LinSystem",
    "NonLinModel",
    "NonLinSystem",
    "HybridLinNLModel",
    "HybridSystem",

    # Simulation specs / jobs / results
    "SimSpec",
    "SimJob",
    "SimResult",
    "SimSpecNL",
    "SimJobNL",
    "SimResultNL",
    "SplitSpec",
    "SimJobSplit",
    "SimResultSplit",

    # Runners
    "RunnerSpec",
    "ResultCase",
    "FailedCase",
    "RunOutcome",
    "run_cases",
    "run_plan",

    # Sweeps
    "Case",
    "SweepPlan",
    "GridNode",
    "SequenceNode",
    "MonteCarloNode",
    "nest",

    # Study API
    "StudyPlan",
    "RegimenSpec",
    "ArmSpec",
    "ExecutionPolicy",
    "cohort",
    "grid",
    "sequence",
    "subjects",
    "arms",
    "expert",
    "run_study",

    # Regimen / inputs
    "DoseEvent",
    "UFunctionEvent",
    "ev",
    "InputOptions",

    # Datasets / exports
    "VarSpec",
    "DoseSpec",
    "DatasetDoseSpec",
    "ExportedDoseUnits",
    "derive_exported_dose_units",
    "outcomes_to_long_dataframe",
    "to_pknca_tables",
    "to_nonmem_events",

    # Metrics
    "MRT_system_matrix",
    "MRT_observable_matrix",
    "MRT_partition_matrix",
    "MRT_moments",
    "moment",
    "auc",
    "aumc",
    "CL_moments",
    "Vss_moments",
    "VCLz_moments",
    "AUC_AUMC_impulse_matrix",
    "Vss_general_matrix",
    "Vss_channel_matrix",
    "Vz_no_flipflop_matrix",
    "Vz_flipflop_matrix",

    # R / PKNCA
    "RSession",
    "RIntegrationError",
    "RPy2UnavailableError",
    "RPackageNotInstalledError",
    "RPackageInstallationError",
    "RFunctionExecutionError",
    "ConcentrationColumns",
    "DoseColumns",
    "ConcentrationTableSpec",
    "DoseTableSpec",
    "BLOQControl",
    "UnitsSpec",
    "PKNCAOptionsSpec",
    "IntervalSpec",
    "NCARequest",
    "NCAResult",
    "NCAValidationError",
    "PKNCAClient",
    "PKNCAWrapper",
]
