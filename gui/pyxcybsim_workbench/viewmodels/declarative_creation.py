"""Qt-independent DTOs for declarative source creation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

from .diagnostics import WorkbenchDiagnostic


class DeclarativeSourceKind(StrEnum):
    """Declarative source kinds that can be created by the Workbench."""

    MODEL_SPEC = "model_spec"
    EXPERIMENT_SPEC = "experiment_spec"


@dataclass(frozen=True)
class ModelSpecDraftFields:
    """Explicit fields for a minimal linear `.modelspec` draft."""

    model_name: str = "DraftOneCompartment"
    version: str = "0.1"
    time_unit: str = "h"
    amount_unit: str = "mg"
    input_unit: str = "mg/h"
    volume_unit: str = "L"
    concentration_unit: str = "mg/L"
    state_name: str = "A"
    input_name: str = "u"
    clearance_parameter: str = "CL"
    clearance_value: str = "1.0"
    clearance_unit: str = "L/h"
    volume_parameter: str = "V"
    volume_value: str = "10.0"
    volume_parameter_unit: str = "L"
    observable_name: str = "C"
    family: str = "draft_one_compartment"


@dataclass(frozen=True)
class ExperimentInitialStateDraft:
    """Initial state assignment for an `.experimentspec` draft."""

    name: str
    value: str
    unit: str


@dataclass(frozen=True)
class ExperimentOutputDraft:
    """Output variable declaration for an `.experimentspec` draft."""

    name: str = "Cp"
    source: str = "observable"
    source_name: str | None = None
    unit: str = "mg/L"
    label: str = "Central concentration"


@dataclass(frozen=True)
class ExperimentSpecDraftFields:
    """Explicit fields for a minimal internal `.experimentspec` draft."""

    experiment_name: str = "DraftExperiment"
    version: str = "1.0"
    model_module: str = "core.models_py.models.two_comp_depot"
    model_factory: str = "make_model"
    model_variant: str = "extended"
    model_kind: str = "linear"
    time_unit: str = "h"
    amount_unit: str = "mg"
    input_unit: str = "mg/h"
    volume_unit: str = "L"
    concentration_unit: str = "mg/L"
    start: str = "0"
    end: str = "24"
    dt: str = "1"
    initial_states: tuple[ExperimentInitialStateDraft, ...] = (
        ExperimentInitialStateDraft("Ac", "0", "mg"),
        ExperimentInitialStateDraft("Ap", "0", "mg"),
        ExperimentInitialStateDraft("Adep", "0", "mg"),
    )
    regimen_name: str = "depot"
    dose_cmt: str = "Adep"
    dose_amount: str = "100"
    dose_unit: str = "mg"
    dose_tag: str = "depot"
    cohort_name: str = "nominal"
    arm_name: str = "Depot"
    execution_engine: str = "lin"
    output: ExperimentOutputDraft = field(default_factory=ExperimentOutputDraft)
    dataset_name: str = "observations"
    sample_times: tuple[str, ...] = ("0", "1", "2", "4", "8", "12", "24")


@dataclass(frozen=True)
class DeclarativeSourceDraft:
    """Draft source text plus diagnostics from the authoritative service layer."""

    kind: DeclarativeSourceKind
    name: str
    suggested_filename: str
    text: str
    diagnostics: tuple[WorkbenchDiagnostic, ...]
    analysis: Any | None = None

    @property
    def ok(self) -> bool:
        """Whether the draft has no error diagnostics."""

        return not any(diagnostic.severity == "error" for diagnostic in self.diagnostics)


@dataclass(frozen=True)
class DeclarativeSourceWriteResult:
    """Result of writing an authoritative declarative source file."""

    path: Path
    draft: DeclarativeSourceDraft
    overwritten: bool = False

