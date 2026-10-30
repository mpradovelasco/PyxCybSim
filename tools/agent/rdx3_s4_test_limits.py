"""Explicit S4 pytest campaign limit; load only with -p tools.agent.rdx3_s4_test_limits.

The required sandbox includes three tests that start actual IPython kernels.
S4 prohibits notebook execution. Preserve those tests and report their exact
SKIPs rather than execute them, fake their kernels, or claim their PASS.
No Sources or shared context/client/security regression is removed.
"""
import pytest

KERNEL_TESTS = (
    "tests/gui/test_workbench_import_smoke.py::test_notebook_run_cell_control_requires_advanced_mode",
    "tests/gui/test_workbench_notebook_kernel_service.py::test_notebook_kernel_session_preserves_state_across_cells",
    "tests/gui/test_workbench_notebook_kernel_service.py::test_notebook_kernel_session_emits_execution_events",
)


def pytest_collection_modifyitems(items):
    for item in items:
        if item.nodeid in KERNEL_TESTS:
            item.add_marker(pytest.mark.skip(
                reason="S4 execution limit: real notebook kernel forbidden; editor execution remains unqualified"))


def pytest_exception_interact(call):
    """Expose only OS error codes if an existing sanitized fixture error recurs."""
    error = call.excinfo.value
    for _ in range(4):
        if isinstance(error, OSError):
            print(f"S4_FAILURE_OS_CONTEXT={type(error).__name__};errno={error.errno};"
                  f"winerror={getattr(error, 'winerror', None)}", flush=True)
        error = error.__context__
        if error is None:
            break
