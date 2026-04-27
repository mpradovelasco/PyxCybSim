from __future__ import annotations

import numpy as np
import pytest

from core.metrics.ltimetrics import (
    CLz_general_matrix,
    Vz_no_flipflop_matrix,
    _terminal_real_right_mode,
)


def test_CLz_general_matrix_matches_document_two_compartment_example() -> None:
    """Regression for the peripheral-elimination example used in the metrics notes.

    Two-compartment system with k12 = k21 = 1 h^-1, k10 = 0.5 h^-1,
    k20 = 0.3 h^-1, V1 = 10 L. With the column-origin convention, the
    elimination vector is k0 = -1^T K = (k10, k20).
    """
    k = 1.0
    k10 = 0.5
    k20 = 0.3
    V1 = 10.0

    K = np.array(
        [
            [-(k10 + k), k],
            [k, -(k + k20)],
        ],
        dtype=float,
    )

    CLz = CLz_general_matrix(K, V1)
    assert CLz == pytest.approx(8.314962686336266, rel=1e-12, abs=1e-12)


def test_CLz_equals_terminal_decay_rate_times_Vz_no_flipflop() -> None:
    """For a no-flip-flop terminal phase, CLz = lambda_z * Vz."""
    k = 1.0
    k10 = 0.5
    k20 = 0.3
    V1 = 10.0

    K = np.array(
        [
            [-(k10 + k), k],
            [k, -(k + k20)],
        ],
        dtype=float,
    )

    lambda_z, _ = _terminal_real_right_mode(K)
    Vz = Vz_no_flipflop_matrix(K, V1)
    CLz = CLz_general_matrix(K, V1)

    assert CLz == pytest.approx(lambda_z * Vz, rel=1e-12, abs=1e-12)


def test_CLz_central_elimination_only_equals_V1_times_k10() -> None:
    """If elimination occurs only from central, CLz is V1*k10 for any terminal mode.

    Since k0 = (k10, 0, ..., 0), the terminal-mode formula gives
    CLz = V1 * k10 * (v_z)_central / (v_z)_central = V1*k10.
    """
    V1 = 10.0
    k10 = 0.30
    k12 = 0.25
    k21 = 0.15
    k13 = 0.05
    k31 = 0.08

    K = np.array(
        [
            [-(k10 + k12 + k13), k21, k31],
            [k12, -k21, 0.0],
            [k13, 0.0, -k31],
        ],
        dtype=float,
    )

    CLz = CLz_general_matrix(K, V1)
    assert CLz == pytest.approx(V1 * k10, rel=1e-12, abs=1e-12)
