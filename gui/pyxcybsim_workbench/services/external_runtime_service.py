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
  **lazy**: nothing runs until `probe_external_runtimes()` is called for an
  explicit user request, and the Workbench caches the result for the session
  until the user refreshes it.

The presentation half (`present_external_runtime_report`,
`format_external_runtime_markdown`) is Qt-free: it turns a report into rows and
Markdown, so the window only schedules the probe and displays the result.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from core.runtime_detection import (
    R_STATE_FULL,
    R_STATE_NO_RUNTIME,
    R_STATE_RUNTIME_WITHOUT_BRIDGE,
    ToolchainStatus,
    detect_fmu_runtime,
    detect_modelica_toolchain,
    detect_pknca_package,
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
    #: The probe could not complete (timeout, OS error): not the same as absent.
    probe_error: bool = False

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
        probe_error=status.probe_error,
    )


def _with_instructions(remediation: str) -> str:
    return f"{remediation} See {TOOLCHAIN_INSTRUCTIONS}." if remediation else (
        f"See {TOOLCHAIN_INSTRUCTIONS}."
    )


def probe_external_runtimes() -> ExternalRuntimeReport:
    """Run every capability probe once and return the result.

    This executes subprocess probes (`omc --version`, `Rscript`). It must never
    be called from `create_main_window`; call it only for an explicit user
    request, off the GUI thread.

    The PKNCA package is probed only once an R runtime has been detected, and
    stays a separate item: R and rpy2 being present does not imply PKNCA.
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
            remediation=_with_instructions(modelica.remediation),
            probe_error=modelica.probe_error,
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
            probe_error=r_status.probe_error,
        )
    else:
        r_item = RuntimeAvailability(
            key="r",
            label="R runtime",
            available=False,
            detail=r_status.detail,
            remediation=_with_instructions(r_status.remediation),
            r_state=R_STATE_NO_RUNTIME,
            probe_error=r_status.probe_error,
        )

    items: list[RuntimeAvailability] = [modelica, fmu, r_item]
    if r_state != R_STATE_NO_RUNTIME:
        pknca = _from_status("pknca", "PKNCA R package", detect_pknca_package())
        if not pknca.available:
            pknca = RuntimeAvailability(
                key=pknca.key,
                label=pknca.label,
                available=False,
                detail=pknca.detail,
                remediation=_with_instructions(pknca.remediation),
                probe_error=pknca.probe_error,
            )
        items.append(pknca)

    return ExternalRuntimeReport(probed=True, items=tuple(items))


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
# Presentation: report -> rows -> Markdown. Qt-free, so it is testable without
# a display, and so no presentation rule lives in the window.
# --------------------------------------------------------------------------


class RuntimeStatusKind(StrEnum):
    """How one row reads to the user. Four kinds, never collapsed into one."""

    AVAILABLE = "available"
    OPTIONAL_NOT_INSTALLED = "optional_not_installed"
    UNAVAILABLE = "unavailable"
    CHECK_FAILED = "check_failed"


#: Text markers, so status never depends on colour alone.
STATUS_MARKERS = {
    RuntimeStatusKind.AVAILABLE: "✓ Available",
    RuntimeStatusKind.OPTIONAL_NOT_INSTALLED: "○ Optional component not installed",
    RuntimeStatusKind.UNAVAILABLE: "✗ Not available",
    RuntimeStatusKind.CHECK_FAILED: "! Could not be checked",
}

MODELICA_FMI_GROUP = "OpenModelica and FMI"
R_GROUP = "R"


@dataclass(frozen=True)
class RuntimeStatusRow:
    """One line of the availability view."""

    key: str
    group: str
    title: str
    kind: RuntimeStatusKind
    headline: str
    detail: str = ""
    remediation: str = ""


_TITLES = {
    "modelica": (MODELICA_FMI_GROUP, "OpenModelica toolchain (omc)"),
    "fmu": (MODELICA_FMI_GROUP, "FMI runtime (FMPy, ships with PyxCybSim)"),
    "r": (R_GROUP, "R runtime and in-process bridge (rpy2)"),
    "pknca": (R_GROUP, "PKNCA R package"),
}

_RETRY = "The check did not complete. Use Refresh to try again."


def _headline(item: RuntimeAvailability, kind: RuntimeStatusKind) -> str:
    if kind is RuntimeStatusKind.CHECK_FAILED:
        return "The check did not complete, for example because a tool timed out."
    if item.key == "modelica":
        return (
            "OpenModelica is installed and answers."
            if item.available
            else "OpenModelica was not found: it is not installed, or omc is not on PATH."
        )
    if item.key == "fmu":
        return (
            "The shipped FMI runtime is ready; existing FMUs can be run."
            if item.available
            else "The shipped FMI runtime could not be loaded; the installation may be damaged."
        )
    if item.key == "r":
        if item.r_state == R_STATE_FULL:
            return (
                "R is available and the in-process bridge (rpy2) is installed. "
                "This does not check the PKNCA package; see its own row."
            )
        if item.r_state == R_STATE_RUNTIME_WITHOUT_BRIDGE:
            return (
                "R is available; the optional in-process bridge (rpy2) is not installed. "
                "This is the normal state after installing R."
            )
        return "R was not found: R workflows are unavailable."
    if item.key == "pknca":
        return (
            "PKNCA is installed in the detected R."
            if item.available
            else "PKNCA is not installed in the detected R."
        )
    return "Available." if item.available else "Not available."


def _kind(item: RuntimeAvailability) -> RuntimeStatusKind:
    if item.available:
        return RuntimeStatusKind.AVAILABLE
    if item.probe_error:
        return RuntimeStatusKind.CHECK_FAILED
    if item.r_state == R_STATE_RUNTIME_WITHOUT_BRIDGE:
        return RuntimeStatusKind.OPTIONAL_NOT_INSTALLED
    return RuntimeStatusKind.UNAVAILABLE


def present_external_runtime_report(
    report: ExternalRuntimeReport,
) -> tuple[RuntimeStatusRow, ...]:
    """Turn a probed report into ordered rows; an unprobed report yields none."""

    rows: list[RuntimeStatusRow] = []
    for item in report.items:
        group, title = _TITLES.get(item.key, (MODELICA_FMI_GROUP, item.label))
        kind = _kind(item)
        remediation = _RETRY if kind is RuntimeStatusKind.CHECK_FAILED else item.remediation
        rows.append(
            RuntimeStatusRow(
                key=item.key,
                group=group,
                title=title,
                kind=kind,
                headline=_headline(item, kind),
                detail=item.detail,
                remediation="" if kind is RuntimeStatusKind.AVAILABLE else remediation,
            )
        )
    return tuple(rows)


def present_probe_failure(message: str) -> tuple[RuntimeStatusRow, ...]:
    """Rows for a probe run that raised: every capability reads as not checked."""

    return tuple(
        RuntimeStatusRow(
            key=key,
            group=group,
            title=title,
            kind=RuntimeStatusKind.CHECK_FAILED,
            headline="The availability check failed before it could report.",
            detail=message,
            remediation=_RETRY,
        )
        for key, (group, title) in _TITLES.items()
        if key != "pknca"
    )


def format_external_runtime_markdown(
    rows: tuple[RuntimeStatusRow, ...],
    *,
    checked_at: datetime | None = None,
) -> str:
    """Render availability rows as Markdown for the Workbench dialog."""

    lines = ["# External runtime availability", ""]
    if checked_at is not None:
        lines += [f"Checked at {checked_at:%H:%M:%S}. Use **Refresh** to check again.", ""]
    group = None
    for row in rows:
        if row.group != group:
            group = row.group
            lines += [f"## {group}", ""]
        lines += [f"### {row.title}", "", f"**{STATUS_MARKERS[row.kind]}** — {row.headline}", ""]
        if row.remediation:
            lines += [f"*What to do:* {row.remediation}", ""]
        if row.detail:
            lines += [f"*Details:* `{' '.join(row.detail.split())}`", ""]
    lines += [
        f"Installation instructions for the external toolchains are in `{TOOLCHAIN_INSTRUCTIONS}`, "
        "at the top of the portable folder or the installation folder, or at the root of a "
        "repository checkout.",
    ]
    return "\n".join(lines)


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
