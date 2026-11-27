"""Keep local project Python out of a Workbench process that holds SIWC credentials."""

from core.project_code_boundary import (
    ISOLATION_REQUIRED,
    ISOLATION_REQUIRED_CODE,
    ProjectCodeBoundaryError,
    admit_local_project_code,
    require_protected_actor,
    reserve_credential_host,
)


def enter_credential_host(*, actor_sid=None, actor_sids=()) -> None:
    """Reserve this process for credentials before creating the SIWC service."""
    requested = frozenset(actor_sids) | ({actor_sid} if actor_sid is not None else set())
    if requested:
        from .credential_host_windows import protect_credential_host

        reserve_credential_host(requested, protect=protect_credential_host)
    else:
        reserve_credential_host()
