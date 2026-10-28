"""The cold-import boundary probe must not invalidate public metric exports."""
import sys
from contextlib import nullcontext

import pytest

from tests.test_experiment_spec_nonlinear_hybrid import (
    test_matrix_metric_against_inferred_nonlinear_model_rejects_model_bound as _probe,
)

pytestmark = pytest.mark.sandbox


@pytest.mark.parametrize("interrupted", [False, True])
def test_model_bound_import_probe_preserves_cached_metrics(interrupted):
    import core.api as api
    import core.metrics as metrics
    from core.metrics import ltimetrics, moments

    before = sys.modules["core.metrics.ltimetrics"]
    expected = pytest.raises(RuntimeError, match="probe interrupted") if interrupted else nullcontext()
    with expected, pytest.MonkeyPatch.context() as patch:
        _probe(patch)
        if interrupted:
            raise RuntimeError("probe interrupted")
    assert sys.modules["core.metrics.ltimetrics"] is before is ltimetrics
    for name, module in (("Rbar_matrix", ltimetrics), ("R_matrix", ltimetrics),
                         ("Rbar_moments", moments), ("R_from_profiles", moments)):
        assert getattr(api, name) is getattr(metrics, name) is getattr(module, name)
