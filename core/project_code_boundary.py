"""Process role shared by the Workbench and model resolution."""

from threading import Lock


ISOLATION_REQUIRED = "Project code requires an isolated worker in this Workbench session."
ISOLATION_REQUIRED_CODE = "isolated_project_execution_required"

_lock = Lock()
_credential_host = False
_protected_actors = frozenset()
_local_code_admitted = False


class ProjectCodeBoundaryError(RuntimeError):
    """The process role cannot authorize the requested operation."""


def reserve_credential_host(actors=(), *, protect=None):
    """Reserve the process before opening a credential store."""
    global _credential_host, _protected_actors
    requested = frozenset(actors)
    with _lock:
        if _local_code_admitted:
            raise ProjectCodeBoundaryError("siwc_requires_fresh_workbench_process")
        if requested and not requested.issubset(_protected_actors):
            if _credential_host or protect is None:
                raise ProjectCodeBoundaryError("siwc_actor_boundary_requires_fresh_workbench_process")
            for actor in sorted(requested):
                protect(actor)
            _protected_actors = requested
        _credential_host = True


def require_protected_actor(actor) -> None:
    with _lock:
        if not _credential_host or actor not in _protected_actors:
            raise ProjectCodeBoundaryError("siwc_actor_boundary_not_installed")


def admit_local_project_code() -> bool:
    """Reserve a local execution process for its lifetime, including child kernels."""
    global _local_code_admitted
    with _lock:
        if _credential_host:
            return False
        _local_code_admitted = True
        return True
