"""Safe planning helpers for OMEdit integration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OMEditOpenRequest:
    """A planned OMEdit launch command; no process is started by this service."""

    command: tuple[str, ...]
    modelica_class: str | None = None
    package_path: Path | None = None
    launch_allowed: bool = False
    message: str = "OMEdit command planned; process launch is intentionally external."

    def __post_init__(self) -> None:
        object.__setattr__(self, "command", tuple(self.command))
        if self.package_path is not None:
            object.__setattr__(self, "package_path", Path(self.package_path))


def build_omedit_open_request(
    *,
    modelica_class: str | None = None,
    package_path: str | Path | None = None,
    executable: str = "OMEdit",
) -> OMEditOpenRequest:
    """Plan an OMEdit command without launching a platform process."""

    command: list[str] = [executable]
    package = None if package_path is None else Path(package_path)
    if package is not None:
        command.append(str(package))
    if modelica_class:
        command.extend(("--select", modelica_class))
    return OMEditOpenRequest(
        command=tuple(command),
        modelica_class=modelica_class,
        package_path=package,
    )
