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


def test_CLz_general_matrix_forced_by_ka_requires_input_mapping() -> None:
    """A controlling depot rate alone is not enough to define forced CLz."""
    K = np.array(
        [
            [-1.5, 1.0],
            [1.0, -1.3],
        ],
        dtype=float,
    )

    with pytest.raises(ValueError, match="B must be provided"):
        CLz_general_matrix(K, 10.0, ka=0.05)


def test_CLz_general_matrix_forced_by_ka_matches_manual_distribution() -> None:
    """Forced FF CLz uses w ∝ -(K + ka I)^-1 B u, not the intrinsic eigenmode."""
    k = 1.0
    k10 = 0.5
    k20 = 0.3
    V1 = 10.0
    ka = 0.05

    K = np.array(
        [
            [-(k10 + k), k],
            [k, -(k + k20)],
        ],
        dtype=float,
    )
    B = np.array(
        [
            [1.0, 0.0],
            [0.0, 1.0],
        ],
        dtype=float,
    )
    u = np.array([0.0, 1.0], dtype=float)  # controlling route feeds compartment 2

    forced = -np.linalg.solve(K + ka * np.eye(2), B @ u.reshape(-1, 1))
    forced = forced.reshape(-1)
    if forced[0] < 0:
        forced = -forced
    ratio = forced / forced[0]
    k0 = -np.sum(K, axis=0)
    expected = V1 * float(np.dot(k0, ratio))

    CLz = CLz_general_matrix(K, V1, ka=ka, B=B, u=u, j=None)

    assert CLz == pytest.approx(expected, rel=1e-12, abs=1e-12)
    assert CLz != pytest.approx(CLz_general_matrix(K, V1), rel=1e-6, abs=1e-6)


def test_CLz_general_matrix_forced_by_ka_accepts_channel_index() -> None:
    """The forced direction can be selected by channel index, as in CL_general_matrix."""
    K = np.array(
        [
            [-1.5, 1.0],
            [1.0, -1.3],
        ],
        dtype=float,
    )
    B = np.eye(2)

    by_channel = CLz_general_matrix(K, 10.0, ka=0.05, B=B, j=2)
    by_u = CLz_general_matrix(K, 10.0, ka=0.05, B=B, u=np.array([0.0, 1.0]), j=None)

    assert by_channel == pytest.approx(by_u, rel=1e-12, abs=1e-12)


@pytest.mark.sandbox
@pytest.mark.parametrize("fn", [Vz_no_flipflop_matrix, CLz_general_matrix])
def test_explicit_c_rejects_degenerate_mode_without_changing_legacy(fn) -> None:
    """Legacy eigenvector selection survives; explicit C cannot certify a tie."""
    K = -np.eye(2)
    assert fn(K, 10.0) == pytest.approx(10.0, rel=1e-12, abs=1e-12)
    with pytest.raises(ValueError, match="simple real dominant"):
        fn(K, C=[0.1, 0.1])


@pytest.mark.sandbox
@pytest.mark.parametrize("fn", [Vz_no_flipflop_matrix, CLz_general_matrix])
def test_explicit_c_does_not_use_faster_real_or_complex_projection(fn) -> None:
    # The slow pair is -1 +/- i; the existing selector can find the real -2.
    # The new C contract rejects it rather than call -2 the dominant mode.
    K = np.array([[-1., -1., 0.], [1., -1., 0.], [0., 0., -2.]])
    kwargs = {"check_convention": False} if fn is CLz_general_matrix else {}
    with pytest.raises(ValueError, match="simple real dominant"):
        fn(K, C=[0., 0., 0.1], **kwargs)
    with pytest.raises(ValueError, match="simple real dominant"):
        fn(K[:2, :2], C=[0.1, 0.1], require_real_terminal=False, **kwargs)
