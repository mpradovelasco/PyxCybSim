"""sweeps_runner_demo.py

Small runnable demo of the sweep runner (step 2).

This script is notebook-friendly: copy/paste cells or run the whole file.

What it demonstrates
--------------------
1) Nested (tree) design: cohort -> subject -> therapy
2) Dispatch + execution using the linear SimulationManager
3) Collecting outputs into a tabular structure for quick inspection

PK context
----------
- cohort: e.g. healthy vs hepatic impairment
- subject: virtual subjects in each cohort
- therapy: different regimens/doses in a crossover design

Here we use a minimal 1-state toy PK model:
    dA/dt = -k A + u
and interpret:
    k ~ CL/V (global first-order elimination)
    u ~ infusion rate (arbitrary units)

Replace the toy model with your actual LinModel/NonLinModel.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np

from pkmetrics.models_py.linmodels import LinMatrices, LinModel
from pkmetrics.scenarios.engines import SimSpec
from pkmetrics.scenarios.runners import FailedCase, ResultCase, RunnerSpec, run_cases
from pkmetrics.scenarios.sweeps import SequenceNode, SweepPlan, nest


@dataclass(frozen=True)
class ToyParams:
    k: float = 1.0


def toy_builder(p: ToyParams) -> LinMatrices:
    K = np.array([[-float(p.k)]])
    B = np.array([[1.0]])
    return LinMatrices(K=K, B=B)


def cohort_map(value: str, ctx: Dict[str, Any]):
    # Cohort-level typical values (illustrative)
    if value == "hepatic_impairment":
        return {"k": 0.6}, {"cohort": value, "label": value}
    return {"k": 1.0}, {"cohort": value, "label": value}


def therapy_map(dose: float, ctx: Dict[str, Any]):
    # Encode a "therapy" by changing the constant infusion u via meta.
    # (In real use, you'd encode regimen/route as overrides used by your model builder.)
    return {}, {"dose": float(dose), "label": f"dose={dose}"}


def main() -> None:
    model = LinModel(name="toy", params=ToyParams(k=1.0), builder=toy_builder)

    plan = nest(
        SequenceNode(name="cohort", values=["healthy", "hepatic_impairment"], key=None, map_value=cohort_map),
        nest(
            SequenceNode(name="subject", values=list(range(3)), key="subject_id"),
            nest(
                SequenceNode(name="therapy", values=[0.5, 1.0, 2.0], key=None, map_value=therapy_map),
            ),
        ),
    )

    # Common simulation spec (u is constant here; we will override it per case using meta['dose']).
    base_spec = SimSpec(t=np.linspace(0, 5.0, 51), A0=np.array([0.0]), u=1.0, method="zoh", dt=0.05)

    rs = RunnerSpec(backend="serial", n_workers=1)

    # Run by first generating cases, then executing with per-case u.
    # For simplicity, we re-run run_plan three times with different u values (one per therapy).
    # In your real workflow, you'd incorporate u/regimen into overrides and let the model/engine handle it.

    outcomes: List[Dict[str, Any]] = []

    # We implement therapy via meta['dose'], so we adapt spec per case after generation.
    # To keep the runner API small, we show a notebook-style approach here:
    from pkmetrics.scenarios.sweeps import generate_cases

    cases = list(generate_cases(plan, seed=0))
    for c in cases:
        spec = SimSpec(t=base_spec.t, A0=base_spec.A0, u=float(c.meta.get("dose", 1.0)), method=base_spec.method, dt=base_spec.dt)
        out = run_cases(model, [c], spec, rs)
        oc = out[0]
        if isinstance(oc, FailedCase):
            outcomes.append({**c.meta, **c.overrides, "status": "failed", "error": oc.error_msg})
        else:
            r = oc.result
            A_end = float(np.asarray(r.A)[-1, 0])
            outcomes.append({**c.meta, **c.overrides, "status": "ok", "A_end": A_end})

    # Present a compact table
    try:
        import pandas as pd

        df = pd.DataFrame(outcomes)
        cols = [c for c in ["cohort", "subject_id", "dose", "k", "status", "A_end"] if c in df.columns]
        print(df[cols].head(12).to_string(index=False))
    except Exception:
        # Fallback
        for row in outcomes[:12]:
            print(row)


if __name__ == "__main__":
    main()
