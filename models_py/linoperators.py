"""
models_py.linoperators
Linear (LTI) operators used across models.

Currently includes a discrete causal convolution evaluator for scalar-input/scalar-output
continuous-time LTI state-space models:

    x'(t) = K x(t) + B u(t)
    y(t)  = C x(t)

with stable K, and u sampled on a uniform/non-uniform grid t[k].
"""
from __future__ import annotations
from typing import Any, Optional
import numpy as np
from scipy.linalg import expm

from ownSetting.units import strip_units_array

def lti_convolve_discrete(
    K: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    t: Any,
    u: Any,
) -> np.ndarray:
    """Discrete causal convolution y(t) = ∫_0^t C e^{K(t-τ)} B u(τ) dτ, using a left-rectangle rule.

    Parameters
    ----------
    K : (n,n) ndarray
        System matrix (continuous-time).
    B : (n,1) ndarray
        Input vector (scalar input).
    C : (1,n) ndarray
        Output row vector (scalar output).
    t : array-like
        Time grid (monotone, includes t[0]=0).
    u : array-like
        Input samples aligned with t (u[k] is the discrete representation of u(t) assuming a zero order hold on each sampling interval

    Returns
    -------
    y : (len(t),) ndarray
        Output samples.
    """
    t = strip_units_array(t).astype(float)
    u = strip_units_array(u).astype(float)

    if t.ndim != 1:
        raise ValueError("t must be a 1D array.")
    if len(t) != len(u):
        raise ValueError("u must have the same length as t.")
    if len(t) == 0:
        return np.array([], dtype=float)

    dt = np.diff(t, prepend=t[0])
    y = np.zeros_like(t, dtype=float)

    # O(N^2) reference implementation; adequate for moderate N (e.g., dt=0.05 up to 72 h)
    for i, ti in enumerate(t):
        acc = 0.0
        for j in range(i + 1):
            tau = ti - t[j]
            H = expm(K * tau) @ B
            acc += float(C @ H) * u[j] * dt[j]
        y[i] = acc
    return y
