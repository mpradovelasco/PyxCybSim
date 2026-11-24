"""Keep local project Python out of a Workbench process that holds SIWC credentials."""

from threading import Lock


ISOLATION_REQUIRED = "Project code requires an isolated worker in this Workbench session."
ISOLATION_REQUIRED_CODE = "isolated_project_execution_required"

_lock = Lock()
_credential_host = False
_local_code_admitted = False


class ProjectCodeBoundaryError(RuntimeError):
    """The current process has already admitted project Python."""


def enter_credential_host() -> None:
    """Reserve this process for credentials before creating the SIWC service."""
    global _credential_host
    with _lock:
        if _local_code_admitted:
            raise ProjectCodeBoundaryError("siwc_requires_fresh_workbench_process")
        _credential_host = True


def admit_local_project_code() -> bool:
    """Reserve a local execution process for its lifetime, including child kernels."""
    global _local_code_admitted
    with _lock:
        if _credential_host:
            return False
        _local_code_admitted = True
        return True
