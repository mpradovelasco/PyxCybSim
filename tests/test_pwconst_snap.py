import pytest

pytestmark = pytest.mark.sandbox

import numpy as np
from core.scenarios.runners import make_pwconst_u


def test_pwconst_snap_avoids_double_pulse():
    """
    Test that replicates a case that break runners in hybrid models.
    """
    dt = 0.1
    pulse = 5.0

    # PW-constant: pulse on [0, dt), zero afterwards
    u = make_pwconst_u(
        times=[0.0, dt],
        values=[[pulse], [0.0]],
    )

    # Simulate floating-point drift: slightly below knot
    t_almost_dt = dt - 1e-14 * dt

    # Must snap to knot -> second interval -> zero
    val = u(t_almost_dt)

    assert np.isclose(val[0], 0.0)
    
    
def test_pwconst_no_snap_inside_interval():
    """
    No snap in middle of interval: we assure the normal behaviour.
    """
    dt = 0.1
    pulse = 5.0

    u = make_pwconst_u(
        times=[0.0, dt],
        values=[[pulse], [0.0]],
    )

    t_mid = 0.5 * dt  # clearly inside first interval
    val = u(t_mid)

    assert np.isclose(val[0], pulse)
    
    
def test_pwconst_multiple_intervals():
    """
    Robustness multi-interval.
    """
    times = [0.0, 0.1, 0.2]
    values = [[1.0], [2.0], [3.0]]

    u = make_pwconst_u(times=times, values=values)

    # Near first knot
    t1 = 0.1 - 1e-14
    assert np.isclose(u(t1)[0], 2.0)

    # Near second knot
    t2 = 0.2 - 1e-14
    assert np.isclose(u(t2)[0], 3.0)

