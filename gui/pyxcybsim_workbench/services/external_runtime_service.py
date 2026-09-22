"""External-runtime availability for the Workbench.

This service reports whether the external toolchains PyxCybSim depends on are
usable. It consumes the single implementation in `core.runtime_detection`
rather than re-deriving any check, so the Workbench and
`tools/agent/preflight_runtime.py` can never disagree about the same runtime.

Three contracts shape it:

* **D3** excludes the OpenModelica toolchain and the R runtime from every
  distributed artifact, so their availability varies per machine and must be
  detected rather than assumed.
* **D4a** leaves rpy2 unshipped as an optional post-installation component, so
  its import probe is genuinely informative here.
* The startup contract forbids probes on the startup path. Probes are therefore
  **lazy**: nothing runs until `refresh()` is called, and results are cached for
  the session until explicitly refreshed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.runtime_detection import (
    R_STATE_FULL,
    R_STATE_NO_RUNTIME,
    R_STATE_RUNTIME_WITHOUT_BRIDGE,
    ToolchainStatus,
    detect_fmu_runtime,
    detect_modelica_toolchain,
    detect_r_state,
)

from ..viewmodels.external_simulation_builder import ExternalRuntimeEvidenceStatus

#: Where the shipped instructions for the excluded toolchains live, relative to
#: the distribution root. Phase 4 owns that document; help references it.
TOOLCHAIN_INSTRUCTIONS = "INSTALL-TOOLCHAINS.md"

#: Shown when R is present but the optional in-process bridge is not. This is
#: the normal out-of-the-box condition for a user who has R, not an error.
RPY2_POST_INSTALL_HINT = (
    "R is available. In-process PKNCA computation additionally needs the optional "
    "rpy2 component, which is not shipped because it is GPL-2.0-or-later. "
    f"See {TOOLCHAIN_INSTRUCTIONS} for the install command."
)


@dataclass(frozen=True)
class RuntimeAvailability:
    """What the GUI shows for one external capability."""

    key: str
    label: str
    available: bool
    detail: str
    remediation: str = ""
    #: Set only for the R capability, to keep its three states distinguishable.
    r_state: str = ""

    @property
    def needs_attention(self) -> bool:
        """Whether absence should be surfaced as something the user can fix.

        The R-present-without-rpy2 state is deliberately excluded: it is an
        available optional capability, not a fault.
        """

        return not self.available and self.r_state != R_STATE_RUNTIME_WITHOUT_BRIDGE


@dataclass
class ExternalRuntimeReport:
    """Cached availability for every external capability, plus its freshness."""

    probed: bool = False
    items: tuple[RuntimeAvailability, ...] = field(default_factory=tuple)

    def by_key(self, key: str) -> RuntimeAvailability | None:
        for item in self.items:
            if item.key == key:
                return item
        return None


def _from_status(key: str, label: str, status: ToolchainStatus) -> RuntimeAvailability:
    return RuntimeAvailability(
        key=key,
        label=label,
        available=status.available,
        detail=status.detail,
        remediation=status.remediation,
    )


def probe_external_runtimes() -> ExternalRuntimeReport:
    """Run every capability probe once and return the result.

    This executes subprocess probes (`omc --version`, `Rscript`). It must never
    be called from `create_main_window`; call it lazily, on demand or
    asynchronously after the window is shown.
    """

    modelica = _from_status(
        "modelica",
        "OpenModelica toolchain",
        detect_modelica_toolchain(),
    )
    if not modelica.available:
        modelica = RuntimeAvailability(
            key=modelica.key,
            label=modelica.label,
            available=False,
            detail=modelica.detail,
            remediation=(
                f"{modelica.remediation} See {TOOLCHAIN_INSTRUCTIONS}."
                if modelica.remediation
                else f"See {TOOLCHAIN_INSTRUCTIONS}."
            ),
        )

    fmu = _from_status("fmu", "FMI runtime (FMPy)", detect_fmu_runtime())

    r_state, r_status = detect_r_state()
    if r_state == R_STATE_FULL:
        r_item = RuntimeAvailability(
            key="r",
            label="R bridge",
            available=True,
            detail=r_status.detail,
            r_state=r_state,
        )
    elif r_state == R_STATE_RUNTIME_WITHOUT_BRIDGE:
        r_item = RuntimeAvailability(
            key="r",
            label="R bridge (optional component not installed)",
            available=False,
            detail=r_status.detail,
            remediation=RPY2_POST_INSTALL_HINT,
            r_state=r_state,
        )
    else:
        r_item = RuntimeAvailability(
            key="r",
            label="R runtime",
            available=False,
            detail=r_status.detail,
            remediation=(
                f"{r_status.remediation} See {TOOLCHAIN_INSTRUCTIONS}."
                if r_status.remediation
                else f"See {TOOLCHAIN_INSTRUCTIONS}."
            ),
            r_state=R_STATE_NO_RUNTIME,
        )

    return ExternalRuntimeReport(probed=True, items=(modelica, fmu, r_item))


def summarize_external_runtime_report(
    report: ExternalRuntimeReport,
) -> tuple[tuple[str, str], ...]:
    """Return stable metadata pairs for status panels or logs."""

    if not report.probed:
        return (("probed", "false"),)
    pairs: list[tuple[str, str]] = [("probed", "true")]
    for item in report.items:
        pairs.append((item.key, "available" if item.available else "unavailable"))
    return tuple(pairs)


# --------------------------------------------------------------------------
# Developer-route planning affordance.
#
# Retained because it is still useful from a repository checkout, but it is no
# longer the only behavior: the command below cannot exist inside a distributed
# artifact, which has no conda, no om_env and no tools/ tree.
# --------------------------------------------------------------------------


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
    """Return the canonical Modelica/FMU preflight command without running it.

    Developer route only. Use `probe_external_runtimes` for the answer itself.
    """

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
