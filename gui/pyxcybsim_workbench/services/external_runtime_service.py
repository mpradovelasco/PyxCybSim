"""Planning helpers for optional external runtimes."""

from __future__ import annotations

from dataclasses import dataclass

from ..viewmodels.external_simulation_builder import ExternalRuntimeEvidenceStatus


@dataclass(frozen=True)
class ExternalRuntimePreflightRequest:
    """A planned preflight command; this service never executes it."""

    runtimes: tuple[str, ...]
    command: tuple[str, ...]
    evidence_status: ExternalRuntimeEvidenceStatus = (
        ExternalRuntimeEvidenceStatus.PREFLIGHT_PLANNED
    )
    message: str = "Preflight command planned; no external runtime was executed."

    def __post_init__(self) -> None:
        object.__setattr__(self, "runtimes", tuple(self.runtimes))
        object.__setattr__(self, "command", tuple(self.command))


def build_external_runtime_preflight_request(
    *,
    include_modelica: bool = True,
    include_fmu: bool = True,
) -> ExternalRuntimePreflightRequest:
    """Return the canonical Modelica/FMU preflight command without running it."""

    runtimes: list[str] = []
    if include_modelica:
        runtimes.append("modelica")
    if include_fmu:
        runtimes.append("fmu")
    if not runtimes:
        runtimes.append("modelica")
        runtimes.append("fmu")

    command = (
        "conda",
        "run",
        "--no-capture-output",
        "-n",
        "om_env",
        "python",
        "tools/agent/preflight_runtime.py",
        *runtimes,
    )
    return ExternalRuntimePreflightRequest(runtimes=tuple(runtimes), command=command)


def summarize_external_runtime_preflight_request(
    request: ExternalRuntimePreflightRequest,
) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels or logs."""

    return (
        ("runtimes", ",".join(request.runtimes)),
        ("evidence_status", request.evidence_status.value),
        ("command", " ".join(request.command)),
        ("message", request.message),
    )
