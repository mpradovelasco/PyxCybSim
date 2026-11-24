"""Workbench action eligibility policy.

This module is intentionally Qt-free: widgets and menu glue consume the plan
instead of re-deriving source ownership or workflow eligibility locally.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core.config.paths import is_inside_installation

from ..modes import WorkbenchMode

#: Shown wherever a detach affordance is unavailable only because of the mode.
DETACH_REQUIRES_ADVANCED_MESSAGE = (
    "Detaching generated artifacts requires Advanced mode; Standard mode protects them."
)

GENERATED_ARTIFACT_KINDS = frozenset(
    {
        "generated_model_module",
        "generated_experiment_runner",
        "generated_simulation_builder_script",
        "generated_notebook",
    }
)
OUTPUT_ARTIFACT_KINDS = frozenset(
    {
        "dataset_output",
        "metric_output",
        "summary_output",
        "export_output",
    }
)
EXTERNAL_ARTIFACT_KINDS = frozenset({"external_fmu", "external_modelica"})


@dataclass(frozen=True)
class ArtifactActionPolicy:
    """Role-aware action eligibility for one tree node or active document."""

    node_kind: str
    artifact_kind: str = ""
    source_status: str = ""
    workspace_target: str = ""
    path: Path | None = None
    authoritative_source_path: Path | None = None
    read_only_recommended: bool = False
    can_open: bool = False
    can_open_external: bool = False
    can_copy_path: bool = False
    can_reveal: bool = False
    can_rename: bool = False
    can_delete: bool = False
    delete_requires_protection_warning: bool = False
    can_detach: bool = False
    can_open_authoritative_source: bool = False
    can_open_in_experiment: bool = False
    can_open_in_model: bool = False
    can_refresh: bool = False
    can_expand_collapse: bool = False
    can_validate_model: bool = False
    can_lower_model: bool = False
    can_generate_python_model: bool = False
    can_open_generated_model_module: bool = False
    can_validate_experiment: bool = False
    can_bind_lower_experiment: bool = False
    can_execute_experiment: bool = False
    can_generate_runner: bool = False
    can_generate_notebook: bool = False
    can_open_builder_json: bool = False
    can_show_diagnostics: bool = False
    can_show_monitor_datasets: bool = False
    can_show_monitor_metrics: bool = False
    can_show_monitor_summaries: bool = False
    can_open_external_runtime_artifact: bool = False
    diagnostic: str = ""

    @property
    def is_artifact(self) -> bool:
        return self.path is not None

    @property
    def is_generated_or_protected(self) -> bool:
        return (
            self.read_only_recommended
            or self.artifact_kind in GENERATED_ARTIFACT_KINDS
            or self.source_status in {"generated", "stale_generated", "output", "external_artifact"}
        )


def plan_artifact_action_policy(
    *,
    node_kind: str,
    artifact_kind: str = "",
    source_status: str = "",
    workspace_target: str = "",
    path: str | Path | None = None,
    authoritative_source_path: str | Path | None = None,
    read_only_recommended: bool = False,
) -> ArtifactActionPolicy:
    """Return the shared action policy for a project-tree node or document."""

    resolved_path = None if path is None else Path(path)
    resolved_source = None if authoritative_source_path is None else Path(authoritative_source_path)
    normalized_node = _value(node_kind)
    kind = _value(artifact_kind)
    status = _value(source_status)
    target = _value(workspace_target)

    if resolved_path is None:
        folder_like = normalized_node in {"project", "folder"}
        return ArtifactActionPolicy(
            node_kind=normalized_node,
            can_refresh=folder_like,
            can_expand_collapse=folder_like,
            diagnostic="Project/folder node: refresh and expand/collapse actions only."
            if folder_like
            else "No artifact action is available.",
        )

    is_experiment = target == "experiment" or kind in {
        "experiment_spec",
        "generated_experiment_runner",
        "generated_notebook",
    }
    is_model = target == "model" or kind in {
        "model_spec",
        "generated_model_module",
    }
    is_builder = target == "builder" or kind == "simulation_builder"
    is_monitor = target == "monitor" or kind in OUTPUT_ARTIFACT_KINDS
    is_external = kind in EXTERNAL_ARTIFACT_KINDS or status == "external_artifact"
    is_python = resolved_path.suffix.lower() == ".py"
    is_notebook = resolved_path.suffix.lower() == ".ipynb" or "notebook" in kind
    installed = is_inside_installation(resolved_path)
    generated_or_protected = (
        read_only_recommended
        or kind in GENERATED_ARTIFACT_KINDS
        or status in {"generated", "stale_generated", "output", "external_artifact"}
    )

    return ArtifactActionPolicy(
        node_kind=normalized_node,
        artifact_kind=kind,
        source_status=status,
        workspace_target=target,
        path=resolved_path,
        authoritative_source_path=resolved_source,
        read_only_recommended=read_only_recommended,
        can_open=True,
        can_open_external=not installed,
        can_copy_path=True,
        can_reveal=True,
        can_rename=not installed and not generated_or_protected,
        can_delete=not installed,
        delete_requires_protection_warning=generated_or_protected,
        can_detach=not installed and kind in GENERATED_ARTIFACT_KINDS,
        can_open_authoritative_source=resolved_source is not None,
        can_open_in_experiment=(is_python or is_notebook) and target != "experiment",
        can_open_in_model=is_python and target != "model",
        can_refresh=True,
        can_validate_model=kind == "model_spec",
        can_lower_model=kind == "model_spec",
        can_generate_python_model=not installed and kind == "model_spec",
        can_open_generated_model_module=kind == "model_spec",
        can_validate_experiment=kind == "experiment_spec",
        can_bind_lower_experiment=kind == "experiment_spec",
        can_execute_experiment=kind == "experiment_spec",
        can_generate_runner=not installed and kind == "experiment_spec",
        can_generate_notebook=not installed and kind == "generated_experiment_runner",
        can_open_builder_json=is_builder,
        can_show_diagnostics=is_experiment or is_model or is_monitor,
        can_show_monitor_datasets=is_monitor,
        can_show_monitor_metrics=is_monitor,
        can_show_monitor_summaries=is_monitor,
        can_open_external_runtime_artifact=is_external,
        diagnostic=_diagnostic_for_artifact(
            kind=kind,
            status=status,
            target=target,
            generated_or_protected=generated_or_protected,
        ),
    )


def effective_detach_allowed(artifact_detachable: bool, mode: WorkbenchMode | str) -> bool:
    """Whether a detach affordance is actionable: the artifact allows it AND the mode does.

    The two halves keep their own owners: artifact detachability comes from the
    artifact policy, and "detach is Advanced-only" from
    `WorkbenchMode.can_detach_generated_artifacts`. This is the only place they meet.
    """

    return bool(artifact_detachable) and WorkbenchMode.parse(mode).can_detach_generated_artifacts


def effective_can_detach(policy: ArtifactActionPolicy, mode: WorkbenchMode | str) -> bool:
    """Effective availability of the project-tree Detach Copy action."""

    return effective_detach_allowed(policy.can_detach, mode)


def detach_action_tooltip(policy: ArtifactActionPolicy, mode: WorkbenchMode | str) -> str:
    """Tooltip for Detach Copy, naming the mode when the mode is the only obstacle."""

    if policy.can_detach and not effective_can_detach(policy, mode):
        return DETACH_REQUIRES_ADVANCED_MESSAGE
    return action_enabled_tooltip(
        "Detach Copy",
        enabled=effective_can_detach(policy, mode),
        policy=policy,
    )


def action_enabled_tooltip(action_label: str, *, enabled: bool, policy: ArtifactActionPolicy) -> str:
    """Return a consistent tooltip/status text for enabled or unavailable actions."""

    if enabled:
        return f"{action_label}: {policy.diagnostic}"
    if not policy.is_artifact:
        return f"{action_label} is unavailable until an artifact is selected or active."
    if action_label.lower().startswith("rename") and policy.is_generated_or_protected:
        return "Rename is disabled for generated/protected artifacts; detach or edit the authoritative source."
    if action_label.lower().startswith("detach"):
        return "Detach is available only for generated/protected artifacts with a copy workflow."
    return f"{action_label} is unavailable for {policy.artifact_kind or policy.node_kind}."


def _diagnostic_for_artifact(
    *,
    kind: str,
    status: str,
    target: str,
    generated_or_protected: bool,
) -> str:
    if generated_or_protected:
        return "Generated/protected artifact: inspect, open externally with caution, or detach before editing."
    if kind in {"model_spec", "experiment_spec", "simulation_builder"}:
        return "Authoritative source artifact: workspace actions are available."
    if status == "detached":
        return "Detached/user-owned artifact: editable in an explicit workspace."
    if target == "source_inspector":
        return "Inspection artifact: open in a workspace explicitly to edit when policy allows."
    return "Project artifact: safe file and workspace actions are available."


def _value(value: object) -> str:
    return "" if value is None else str(getattr(value, "value", value))
