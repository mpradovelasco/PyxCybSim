"""Keep local project Python out of a Workbench process that holds SIWC credentials."""

from threading import Lock


ISOLATION_REQUIRED = "Project code requires an isolated worker in this Workbench session."
ISOLATION_REQUIRED_CODE = "isolated_project_execution_required"

_lock = Lock()
_credential_host = False
_protected_actors = frozenset()
_local_code_admitted = False


class ProjectCodeBoundaryError(RuntimeError):
    """The current process has already admitted project Python."""


def enter_credential_host(*, actor_sid=None, actor_sids=()) -> None:
    """Reserve this process for credentials before creating the SIWC service."""
    global _credential_host, _protected_actors
    requested = frozenset(actor_sids) | ({actor_sid} if actor_sid is not None else set())
    with _lock:
        if _local_code_admitted:
            raise ProjectCodeBoundaryError("siwc_requires_fresh_workbench_process")
        if requested and not requested.issubset(_protected_actors):
            if _credential_host:
                raise ProjectCodeBoundaryError("siwc_actor_boundary_requires_fresh_workbench_process")
            from .credential_host_windows import protect_credential_host

            for sid in sorted(requested):
                protect_credential_host(sid)
            _protected_actors = requested
        _credential_host = True


def require_protected_actor(actor_sid) -> None:
    """Separate-actor SIWC admission requires protection installed at host startup."""
    with _lock:
        if not _credential_host or actor_sid not in _protected_actors:
            raise ProjectCodeBoundaryError("siwc_actor_boundary_not_installed")


def admit_local_project_code() -> bool:
    """Reserve a local execution process for its lifetime, including child kernels."""
    global _local_code_admitted
    with _lock:
        if _credential_host:
            return False
        _local_code_admitted = True
        return True
