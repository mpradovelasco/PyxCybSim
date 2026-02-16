import numpy as np
from typing import Optional, Dict, Any, Tuple

from pkmetrics.ownsetting.units import strip_units_array


def _f(x, default=None) -> float:
    """Convert scalar possibly-with-units to float."""
    if x is None and default is not None:
        x = default
    return float(strip_units_array(x))


def _sample_positive(
    rng: np.random.Generator,
    dist: str,
    size,
    params: Dict[str, Any],
    *,
    max_tries: int = 50,
) -> np.ndarray:
    """
    Sample strictly positive values (> min_pos) from common distributions.

    Supported dist:
      - "uniform":     params: low (default 0), high
      - "loguniform":  params: low>0, high>0
      - "lognormal":   params: mean (default 0), sigma>0
      - "gamma":       params: shape>0, scale>0 (default 1)
      - "exponential": params: scale>0 (default 1)
      - "normal_pos":  params: loc (default 0), scale>0, min_pos, plus:
            on_fail: "error" | "clip" | "fallback" (default "error")
            fallback: "lognormal" | "exponential" (default "lognormal")
            fallback_* params for chosen fallback

    Notes
    -----
    - All scalar parameters may be given as pint.Quantity; magnitudes are used.
    - For "normal_pos", sampling is repeated on invalid entries up to max_tries.
      Remaining invalid values are handled according to on_fail.
    """
    dist = dist.lower()
    params = {} if params is None else dict(params)

    min_pos = _f(params.get("min_pos", 1e-12))
    if not np.isfinite(min_pos) or min_pos <= 0:
        raise ValueError(f"min_pos must be finite and >0 (got {min_pos})")

    if dist == "uniform":
        low = _f(params.get("low", 0.0))
        high = _f(params.get("high"))
        if high <= low:
            raise ValueError(f"uniform requires high>low (low={low}, high={high})")
        x = rng.uniform(low, high, size=size)

    elif dist == "loguniform":
        low = _f(params.get("low"))
        high = _f(params.get("high"))
        if low <= 0 or high <= 0:
            raise ValueError("loguniform requires low>0 and high>0")
        if high <= low:
            raise ValueError(f"loguniform requires high>low (low={low}, high={high})")
        x = np.exp(rng.uniform(np.log(low), np.log(high), size=size))

    elif dist == "lognormal":
        mean = _f(params.get("mean", 0.0))
        sigma = _f(params.get("sigma", 1.0))
        if sigma <= 0:
            raise ValueError(f"lognormal requires sigma>0 (sigma={sigma})")
        x = rng.lognormal(mean, sigma, size=size)

    elif dist == "gamma":
        shape = _f(params.get("shape"))
        scale = _f(params.get("scale", 1.0))
        if shape <= 0 or scale <= 0:
            raise ValueError("gamma requires shape>0 and scale>0")
        x = rng.gamma(shape, scale, size=size)

    elif dist == "exponential":
        scale = _f(params.get("scale", 1.0))
        if scale <= 0:
            raise ValueError("exponential requires scale>0")
        x = rng.exponential(scale, size=size)

    elif dist == "normal_pos":
        loc = _f(params.get("loc", 0.0))
        scale = _f(params.get("scale", 1.0))
        if scale <= 0:
            raise ValueError("normal_pos requires scale > 0")

        on_fail = str(params.get("on_fail", "error")).lower()
        fallback = str(params.get("fallback", "lognormal")).lower()

        x = rng.normal(loc, scale, size=size)

        tries = 0
        while np.any(x <= min_pos) and tries < max_tries:
            bad = (x <= min_pos)
            x[bad] = rng.normal(loc, scale, size=int(np.sum(bad)))
            tries += 1

        bad = (x <= min_pos)
        if np.any(bad):
            if on_fail == "error":
                raise ValueError(
                    f"normal_pos failed after max_tries={max_tries} "
                    f"(loc={loc}, scale={scale}, min_pos={min_pos}, n_bad={int(bad.sum())}/{x.size})"
                )

            if on_fail == "fallback":
                if fallback == "lognormal":
                    mu = _f(params.get("fallback_mean", 0.0))
                    sig = _f(params.get("fallback_sigma", 1.0))
                    if sig <= 0:
                        raise ValueError("fallback lognormal requires fallback_sigma>0")
                    x[bad] = rng.lognormal(mu, sig, size=int(bad.sum()))
                elif fallback == "exponential":
                    sc = _f(params.get("fallback_scale", 1.0))
                    if sc <= 0:
                        raise ValueError("fallback exponential requires fallback_scale>0")
                    x[bad] = rng.exponential(sc, size=int(bad.sum()))
                else:
                    raise ValueError(f"Unsupported fallback distribution: {fallback}")

            # on_fail == "clip" or after fallback
            x = np.maximum(x, min_pos)

        # ensure strict positivity numerically
        return np.maximum(x, min_pos)

    else:
        raise ValueError(f"Unsupported distribution: {dist}")

    return np.maximum(x, min_pos)


def random_metzler_stable(
    N: int,
    *,
    rng: Optional[np.random.Generator] = None,
    seed: int = 0,
    # Distribución para transferencias off-diagonal
    k_dist: str = "uniform",
    k_params: Optional[Dict[str, Any]] = None,
    # Distribución para eliminaciones (leak) por compartimento
    k0_dist: str = "uniform",
    k0_params: Optional[Dict[str, Any]] = None,
    # Distribución para volúmenes
    V_dist: str = "uniform",
    V_params: Optional[Dict[str, Any]] = None,
    # Estructura del grafo
    p_connect: float = 1.0,
    allow_self: bool = False,
    # Márgenes de estabilidad / robustez
    diag_margin: float = 0.0,
    # Entrada/salida
    input_index: int = 0,
    output_index: int = 0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Dict[str, Any], np.random.Generator]:
    """
    Generate a stable Metzler matrix K (N×N) by compartmental construction.

    Construction
    ------------
    - Off-diagonal transfers: K[i,j] >= 0 for i != j (if edge exists).
    - Leak (elimination) per compartment: k0[j] > 0.
    - Diagonal set by mass balance (column outflow):
          K[j,j] = -(k0[j] + sum_{i!=j} K[i,j]) - diag_margin

    Returns
    -------
    K : (N,N) ndarray
        Metzler and (by construction) Hurwitz-stable for k0>0 and diag_margin>=0.
    B : (N,1) ndarray
        Input selector vector (1 at input_index).
    C : (1,N) ndarray
        Output concentration selector: y = C A, with C[0,output_index] = 1/V[output_index].
    V : (N,) ndarray
        Positive volumes.
    rates : dict
        Metadata: k0, masks, distribution specs, etc.
    rng : np.random.Generator
        RNG used (for reproducibility / continuation).

    Examples
    --------
    Basic usage (defaults are uniform distributions, fully connected):
    >>> K, B, C, V, rates, rng = random_metzler_stable(N=3, seed=123)
    >>> K.shape, B.shape, C.shape, V.shape
    ((3, 3), (3, 1), (1, 3), (3,))

    Sparse connectivity:
    >>> K, B, C, V, rates, rng = random_metzler_stable(N=5, seed=1, p_connect=0.2)
    >>> int(rates["mask_offdiag"].sum()) > 0
    True

    Loguniform transfers + exponential leak:
    >>> K, B, C, V, rates, rng = random_metzler_stable(
    ...     N=4, seed=7,
    ...     k_dist="loguniform", k_params={"low": 1e-3, "high": 5e-1},
    ...     k0_dist="exponential", k0_params={"scale": 0.2},
    ... )

    Truncated normal transfers with explicit fail policy:
    >>> K, B, C, V, rates, rng = random_metzler_stable(
    ...     N=4, seed=5,
    ...     k_dist="normal_pos",
    ...     k_params={"loc": 0.05, "scale": 0.3, "min_pos": 1e-8, "on_fail": "fallback",
    ...              "fallback": "lognormal", "fallback_mean": -3.0, "fallback_sigma": 0.8},
    ... )

    Choose input/output indices:
    >>> K, B, C, V, rates, rng = random_metzler_stable(N=3, seed=11, input_index=0, output_index=2)
    >>> np.argmax(B) == 0 and np.argmax(C) == 2
    True
    """
    if N < 1:
        raise ValueError("N must be >= 1")
    if not (0.0 <= p_connect <= 1.0):
        raise ValueError("p_connect must be in [0,1]")
    if diag_margin < 0:
        raise ValueError("diag_margin must be >= 0")

    if rng is None:
        rng = np.random.default_rng(seed)

    k_params = {} if k_params is None else dict(k_params)
    k0_params = {} if k0_params is None else dict(k0_params)
    V_params = {} if V_params is None else dict(V_params)

    # Defaults (only if user did not specify "high")
    if k_dist == "uniform" and ("high" not in k_params):
        k_params.setdefault("low", 0.01)
        k_params.setdefault("high", 0.4)

    if k0_dist == "uniform" and ("high" not in k0_params):
        k0_params.setdefault("low", 0.02)
        k0_params.setdefault("high", 0.6)

    if V_dist == "uniform" and ("high" not in V_params):
        V_params.setdefault("low", 5.0)
        V_params.setdefault("high", 30.0)

    # Sample leak and volumes (strictly positive)
    k0 = _sample_positive(rng, k0_dist, size=(N,), params=k0_params)
    V = _sample_positive(rng, V_dist, size=(N,), params=V_params)

    # Off-diagonal transfers with sparsity p_connect
    K = np.zeros((N, N), dtype=float)
    mask = rng.random((N, N)) < p_connect
    if not allow_self:
        np.fill_diagonal(mask, False)

    num_edges = int(np.sum(mask))
    if num_edges > 0:
        vals = _sample_positive(rng, k_dist, size=(num_edges,), params=k_params)
        K[mask] = vals

    # Diagonal by column outflow balance
    col_out = np.sum(K, axis=0)
    diag = -(k0 + col_out) - float(strip_units_array(diag_margin))
    np.fill_diagonal(K, diag)

    # B and C
    if not (0 <= input_index < N):
        raise ValueError("input_index out of range")
    if not (0 <= output_index < N):
        raise ValueError("output_index out of range")

    B = np.zeros((N, 1), dtype=float)
    B[input_index, 0] = 1.0

    C = np.zeros((1, N), dtype=float)
    C[0, output_index] = 1.0 / V[output_index]

    rates = {
        "N": N,
        "k0": k0,
        "p_connect": p_connect,
        "k_dist": k_dist,
        "k_params": k_params,
        "k0_dist": k0_dist,
        "k0_params": k0_params,
        "V_dist": V_dist,
        "V_params": V_params,
        "diag_margin": float(strip_units_array(diag_margin)),
        "input_index": input_index,
        "output_index": output_index,
        "mask_offdiag": mask,
    }

    return K, B, C, V, rates, rng
