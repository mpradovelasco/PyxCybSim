"""tests_sweeps.py

Examples of *scenario generation* using the nested sweeps API.

This is intentionally a **script** (not pytest) meant to be read and executed
interactively while validating the sweeps/MC contract.

How to run (from repo root):
    python tests_sweeps.py

The examples focus on samplers, with PK-oriented use-cases:

1) Independent sampling mixing distributions (uniform + log-normal + normal)
2) Correlated (2D) multivariate sampling (e.g. correlated log-normal CL + covariate)
3) Context-dependent sampling (group-level context changes mu/sigma)
4) Replicates with different seeds (reproducibility & uncertainty quantification)
5) History-based 2D proposal sampler (adaptive search / sequential design)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Tuple

import numpy as np

from pkmetrics.scenarios.sweeps import MonteCarloNode, SequenceNode, generate_cases, nest


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _summarize_cases(title: str, cases: List[Any], n_show: int = 5) -> None:
    print("\n" + "=" * 80)
    print(title)
    print(f"n_cases = {len(cases)}")
    for c in cases[:n_show]:
        keys = sorted(c.overrides.keys())
        short = {k: c.overrides[k] for k in keys}
        print(f"- case_id={c.meta.get('case_id')} path={c.meta.get('path')} overrides={short}")


def _positive(x: float, eps: float = 1e-12) -> float:
    """Clamp to positive values (useful when sampling PK parameters)."""

    return float(max(x, eps))


# ---------------------------------------------------------------------------
# 1) Independent sampling mixing distributions
# ---------------------------------------------------------------------------


def example_1_independent_mixed_distributions() -> List[Any]:
    """Independent sampling of parameters with mixed distributions.

    PK use-case:
      - Early exploration / sensitivity around plausible ranges.
      - Typical in discovery stage or early development when uncertainty is wide.

    Here we sample (independently):
      - CL (clearance): log-normal (positive, right-skewed)
      - Vc (central volume): uniform (bounded physiological range)
      - Ka (absorption rate): normal truncated to positive
    """

    def sampler(rng: np.random.Generator, ctx: Mapping[str, Any]) -> Dict[str, Any]:
        # log-normal: if Z ~ N(mu, sigma^2), then exp(Z) is log-normal
        mu_ln_cl, sigma_ln_cl = np.log(10.0), 0.25  # around 10 L/h
        cl = float(np.exp(rng.normal(mu_ln_cl, sigma_ln_cl)))

        vc = float(rng.uniform(5.0, 25.0))  # L
        ka = _positive(rng.normal(1.2, 0.3))  # 1/h
        return {"CL": cl, "Vc": vc, "Ka": ka}

    plan = nest(MonteCarloNode("mc", n=8, sampler=sampler))
    return list(generate_cases(plan, seed=123))


# ---------------------------------------------------------------------------
# 2) Correlated 2D multivariate sampling
# ---------------------------------------------------------------------------


def example_2_correlated_multivariate_dim2() -> List[Any]:
    """Correlated sampling with a 2D multivariate distribution.

    PK/clinical use-case:
      - Clearance (CL) and a disease severity covariate may be correlated.
      - Or two random effects (ETA_CL, ETA_V) with correlated IIV.

    Example:
      (Z1, Z2) ~ N(mu, Sigma)
      CL = exp(Z1)  (log-normal)
      grade = Z2    (continuous severity score)
    """

    mu = np.array([np.log(12.0), 0.0])
    sigma1, sigma2 = 0.35, 0.6
    rho = 0.55
    Sigma = np.array(
        [
            [sigma1**2, rho * sigma1 * sigma2],
            [rho * sigma1 * sigma2, sigma2**2],
        ]
    )

    def sampler(rng: np.random.Generator, ctx: Mapping[str, Any]) -> Dict[str, Any]:
        z = rng.multivariate_normal(mu, Sigma)
        cl = float(np.exp(z[0]))
        grade = float(z[1])
        return {"CL": cl, "DiseaseGrade": grade}

    plan = nest(MonteCarloNode("mc_corr", n=10, sampler=sampler))
    return list(generate_cases(plan, seed=7))


# ---------------------------------------------------------------------------
# 3) Context-dependent sampling (hierarchical)
# ---------------------------------------------------------------------------


def example_3_context_dependent_group_vs_subject() -> List[Any]:
    """Context-dependent sampling.

    Clinical use-case:
      - Different subpopulations (e.g., healthy vs hepatic impairment) have
        different typical CL and variability.
      - Common in popPK: group-level fixed effects + subject-level random effects.

    We build a 2-level design:
      group (2 values) -> subjects (MC draws conditioned on group)
    """

    def group_map(value: str, ctx: Mapping[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        # Put group info in meta for downstream nodes (ctx is meta_acc).
        if value == "healthy":
            mu_ln_cl, sigma_ln_cl = np.log(12.0), 0.25
        elif value == "hepatic_impairment":
            mu_ln_cl, sigma_ln_cl = np.log(6.0), 0.35
        else:
            raise ValueError(value)
        od: Dict[str, Any] = {}
        md = {
            "group": value,
            "mu_ln_cl": float(mu_ln_cl),
            "sigma_ln_cl": float(sigma_ln_cl),
            "label": value,
        }
        return od, md

    group_node = SequenceNode("group", values=["healthy", "hepatic_impairment"], map_value=group_map)

    def subject_sampler(rng: np.random.Generator, ctx: Mapping[str, Any]) -> Dict[str, Any]:
        mu_ln_cl = float(ctx["mu_ln_cl"])
        sigma_ln_cl = float(ctx["sigma_ln_cl"])
        cl = float(np.exp(rng.normal(mu_ln_cl, sigma_ln_cl)))
        return {"CL": cl}

    subject_node = MonteCarloNode("subject", n=4, sampler=subject_sampler)

    plan = nest(group_node, nest(subject_node))
    return list(generate_cases(plan, seed=2026))


# ---------------------------------------------------------------------------
# 4) Multiple replicas with different seeds
# ---------------------------------------------------------------------------


def example_4_multiple_replicas_seeds() -> None:
    """Replicates with different seeds.

    Use-cases:
      - Quantify Monte Carlo error / stability of conclusions.
      - Bootstrap-style exploration of design robustness.
    """

    def sampler(rng: np.random.Generator, ctx: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "CL": float(np.exp(rng.normal(np.log(10.0), 0.3))),
            "Vss": float(rng.uniform(20.0, 80.0)),
        }

    plan = nest(MonteCarloNode("mc", n=6, sampler=sampler))

    for rep, seed in enumerate([1, 2, 3], start=1):
        cases = list(generate_cases(plan, seed=seed, base_meta={"replicate": rep}))
        _summarize_cases(f"Example 4 / replicate {rep} (seed={seed})", cases, n_show=2)


# ---------------------------------------------------------------------------
# 5) History-based 2D proposal sampler (adaptive)
# ---------------------------------------------------------------------------


@dataclass
class ProposalPoint:
    x: float
    y: float
    score: float


def proposal_sampler(rng: np.random.Generator, ctx: Mapping[str, Any]) -> Dict[str, float]:
    """History-based proposal sampler.

    This mimics adaptive search strategies used in practice:
      - sequential design / adaptive dose finding
      - manual surrogate-driven exploration
      - lightweight alternative to full Bayesian optimization

    The sampler itself is intentionally minimal: it looks at previous evaluated
    points and proposes around the current best.
    """

    historial = ctx.get("resultados_previos", [])
    if historial:
        mejor = max(historial, key=lambda p: p.score)
        return {
            "x": float(mejor.x + rng.normal(0.0, 0.1)),
            "y": float(mejor.y + rng.normal(0.0, 0.1)),
        }
    return {"x": float(rng.uniform(0.0, 1.0)), "y": float(rng.uniform(0.0, 1.0))}


def _mock_objective(x: float, y: float) -> float:
    """Toy objective: peak around (0.7, 0.25)."""

    return float(-((x - 0.7) ** 2 + (y - 0.25) ** 2))


def example_5_history_based_proposal() -> None:
    """Adaptive 2D sampling using history.

    PK translation:
      - Let (x, y) represent two regimen knobs, e.g. (dose_scale, tau_scale).
      - score could represent a utility (efficacy - toxicity) computed by
        simulation + NCA metrics.

    Here we show how to keep and feed history via ctx.
    """

    rng = np.random.default_rng(1234)
    ctx: Dict[str, Any] = {"resultados_previos": []}

    for k in range(12):
        prop = proposal_sampler(rng, ctx)
        x, y = float(prop["x"]), float(prop["y"])
        score = _mock_objective(x, y)
        ctx["resultados_previos"].append(ProposalPoint(x=x, y=y, score=score))
        best = max(ctx["resultados_previos"], key=lambda p: p.score)
        print(
            f"iter={k:02d} prop=(x={x:+.3f}, y={y:+.3f}) score={score:+.4f} "
            f"best=(x={best.x:+.3f}, y={best.y:+.3f}) best_score={best.score:+.4f}"
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    cases1 = example_1_independent_mixed_distributions()
    _summarize_cases(
        "Example 1: independent sampling (uniform + log-normal + truncated normal)",
        cases1,
    )

    cases2 = example_2_correlated_multivariate_dim2()
    _summarize_cases("Example 2: correlated 2D sampling (multivariate normal)", cases2)

    cases3 = example_3_context_dependent_group_vs_subject()
    _summarize_cases("Example 3: context-dependent sampling (group -> subject)", cases3)

    example_4_multiple_replicas_seeds()

    print("\n" + "=" * 80)
    print("Example 5: history-based proposal sampler (adaptive search)")
    example_5_history_based_proposal()


if __name__ == "__main__":
    main()
