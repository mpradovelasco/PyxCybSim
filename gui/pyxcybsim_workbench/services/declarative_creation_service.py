"""Draft and save-as services for declarative Workbench sources."""

from __future__ import annotations

import re
from pathlib import Path

from ..viewmodels.declarative_creation import (
    DeclarativeSourceDraft,
    DeclarativeSourceKind,
    DeclarativeSourceWriteResult,
    ExperimentSpecDraftFields,
    ModelSpecDraftFields,
)
from .experimentspec_service import analyze_experiment_spec_text
from .modelspec_service import analyze_model_spec_text


def draft_model_spec(
    fields: ModelSpecDraftFields | None = None,
    *,
    source_name: str | None = None,
) -> DeclarativeSourceDraft:
    """Create a minimal `.modelspec` draft and analyze it without code generation."""

    active = fields or ModelSpecDraftFields()
    text = render_model_spec_draft(active)
    name = active.model_name
    suggested = _suggested_filename(name, ".modelspec")
    analysis = analyze_model_spec_text(
        text,
        source_name=source_name or suggested,
        lower=False,
    )
    return DeclarativeSourceDraft(
        kind=DeclarativeSourceKind.MODEL_SPEC,
        name=name,
        suggested_filename=suggested,
        text=text,
        diagnostics=analysis.diagnostics,
        analysis=analysis,
    )


def draft_experiment_spec(
    fields: ExperimentSpecDraftFields | None = None,
    *,
    source_name: str | None = None,
    model_bound: bool = False,
) -> DeclarativeSourceDraft:
    """Create a minimal `.experimentspec` draft and analyze it without execution."""

    active = fields or ExperimentSpecDraftFields()
    text = render_experiment_spec_draft(active)
    name = active.experiment_name
    suggested = _suggested_filename(name, ".experimentspec")
    analysis = analyze_experiment_spec_text(
        text,
        source_name=source_name or suggested,
        model_bound=model_bound,
        lower=False,
    )
    return DeclarativeSourceDraft(
        kind=DeclarativeSourceKind.EXPERIMENT_SPEC,
        name=name,
        suggested_filename=suggested,
        text=text,
        diagnostics=analysis.diagnostics,
        analysis=analysis,
    )


def render_model_spec_draft(fields: ModelSpecDraftFields) -> str:
    """Render a conservative linear one-compartment `.modelspec` draft."""

    k_expr = f"{fields.clearance_parameter} / {fields.volume_parameter}"
    return "\n".join(
        (
            f"MODEL: {fields.model_name}",
            "TYPE: linear",
            f"VERSION: {fields.version}",
            "",
            "UNITS:",
            f"time: {fields.time_unit}",
            f"amount: {fields.amount_unit}",
            f"input: {fields.input_unit}",
            f"volume: {fields.volume_unit}",
            f"concentration: {fields.concentration_unit}",
            "",
            "PARAMETERS:",
            f"{fields.clearance_parameter} = {fields.clearance_value} {fields.clearance_unit}",
            f"{fields.volume_parameter} = {fields.volume_value} {fields.volume_parameter_unit}",
            "",
            "STATES CORE:",
            fields.state_name,
            "",
            "STATES EXTENDED:",
            fields.state_name,
            "",
            "INPUTS CORE:",
            fields.input_name,
            "",
            "INPUTS EXTENDED:",
            fields.input_name,
            "",
            "KCORE NONZERO:",
            f"K[{fields.state_name},{fields.state_name}] = -({k_expr})",
            "",
            "KEXT NONZERO:",
            f"K[{fields.state_name},{fields.state_name}] = -({k_expr})",
            "",
            "BCORE NONZERO:",
            f"B[{fields.state_name},{fields.input_name}] = 1",
            "",
            "BEXT NONZERO:",
            f"B[{fields.state_name},{fields.input_name}] = 1",
            "",
            "OBSERVABLES CORE:",
            f"{fields.observable_name} = {fields.state_name} / {fields.volume_parameter}",
            "",
            "OBSERVABLES EXTENDED:",
            f"{fields.observable_name} = {fields.state_name} / {fields.volume_parameter}",
            "",
            "META:",
            f"family = {fields.family}",
            "coordinate_system = amount",
            "draft_source = pyxcybsim_workbench",
            "",
        )
    )


def render_experiment_spec_draft(fields: ExperimentSpecDraftFields) -> str:
    """Render a conservative internal `.experimentspec` draft."""

    output = fields.output
    source_name = f"\n    source_name = {output.source_name}" if output.source_name else ""
    initial = "\n".join(
        f"{item.name} = {item.value} {item.unit}" for item in fields.initial_states
    )
    sample_times = ", ".join(fields.sample_times)
    return "\n".join(
        (
            f"EXPERIMENT: {fields.experiment_name}",
            f"VERSION: {fields.version}",
            "",
            "MODEL:",
            f"module: {fields.model_module}",
            f"factory: {fields.model_factory}",
            f"variant: {fields.model_variant}",
            f"kind: {fields.model_kind}",
            "",
            "UNITS:",
            f"time: {fields.time_unit}",
            f"amount: {fields.amount_unit}",
            f"input: {fields.input_unit}",
            f"volume: {fields.volume_unit}",
            f"concentration: {fields.concentration_unit}",
            "",
            "TIME:",
            f"start = {fields.start} {fields.time_unit}",
            f"end = {fields.end} {fields.time_unit}",
            f"dt = {fields.dt} {fields.time_unit}",
            "",
            "INITIAL:",
            initial,
            "",
            "INPUT_OPTIONS:",
            "bolus_mode = state_jump",
            "",
            "REGIMENS:",
            f"REGIMEN {fields.regimen_name}:",
            (
                f"  bolus(time=0 {fields.time_unit}, cmt={fields.dose_cmt}, "
                f"amt={fields.dose_amount} {fields.dose_unit}, tag={fields.dose_tag})"
            ),
            "",
            "STUDY:",
            f"cohort {fields.cohort_name}:",
            "  arms:",
            f"    arm {fields.arm_name}:",
            f"      regimen = {fields.regimen_name}",
            "",
            "EXECUTION:",
            f"engine = {fields.execution_engine}",
            "backend = serial",
            "group_by = regimen",
            "compile_inputs_from = dose_events",
            "return_params = true",
            "",
            "OUTPUTS:",
            "variables:",
            f"  {output.name}:",
            f"    source = {output.source}{source_name}",
            f"    unit = {output.unit}",
            "",
            "DATASETS:",
            f"dataset {fields.dataset_name}:",
            "  kind = long",
            f"  sample_times = [{sample_times}]",
            "  interp = linear",
            "  variables:",
            (
                f"    {output.name} = output:{output.name} "
                f"unit={output.unit} label=\"{output.label}\""
            ),
            "",
            "META:",
            "purpose = workbench_declarative_creation_draft",
            "",
        )
    )


def write_declarative_source(
    draft: DeclarativeSourceDraft,
    path: str | Path,
    *,
    overwrite: bool = False,
    create_parents: bool = False,
) -> DeclarativeSourceWriteResult:
    """Write an authoritative DSL source only when explicitly allowed."""

    target = Path(path)
    _require_expected_suffix(draft, target)
    parent = target.parent
    if not parent.exists():
        if not create_parents:
            raise FileNotFoundError(f"Parent directory does not exist: {parent}")
        parent.mkdir(parents=True, exist_ok=True)
    existed = target.exists()
    if existed and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing source: {target}")
    target.write_text(draft.text, encoding="utf-8")
    return DeclarativeSourceWriteResult(path=target, draft=draft, overwritten=existed)


def _require_expected_suffix(draft: DeclarativeSourceDraft, path: Path) -> None:
    expected = {
        DeclarativeSourceKind.MODEL_SPEC: ".modelspec",
        DeclarativeSourceKind.EXPERIMENT_SPEC: ".experimentspec",
    }[draft.kind]
    if path.suffix.lower() != expected:
        raise ValueError(f"Expected a {expected} path for {draft.kind.value}, got {path}")


def _suggested_filename(name: str, suffix: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower()
    return f"{stem or 'untitled'}{suffix}"

