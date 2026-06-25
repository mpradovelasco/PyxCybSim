"""Modelica/FMU infrastructure helpers.

Importing this package must remain safe in environments without OMPython.
OpenModelica-specific session creation imports OMPython lazily only when a real
session is requested.
"""

from __future__ import annotations

from . import (
    config,
    external_adapter,
    external_dataset_bridge,
    external_datasets,
    external_exports,
    external_nonmem_execution,
    external_pk_exports,
    external_pknca_execution,
    external_population,
    external_runner,
    external_study,
    external_stochastic_population,
    external_timeseries_metrics,
    fmu_runtime,
    fmu_tools,
    om_external_runner,
    om_input_trajectories,
    om_runtime,
    om_session,
)

__all__ = [
    "config",
    "external_adapter",
    "external_dataset_bridge",
    "external_datasets",
    "external_exports",
    "external_nonmem_execution",
    "external_pk_exports",
    "external_pknca_execution",
    "external_population",
    "external_runner",
    "external_study",
    "external_stochastic_population",
    "external_timeseries_metrics",
    "fmu_runtime",
    "fmu_tools",
    "om_external_runner",
    "om_input_trajectories",
    "om_runtime",
    "om_session",
]
