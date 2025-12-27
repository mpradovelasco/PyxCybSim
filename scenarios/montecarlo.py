import numpy as np
from typing import Optional, Dict, Any, Tuple


def _sample_positive(
    rng: np.random.Generator,
    dist: str,
    size,
    params: Dict[str, Any],
    *,
    max_tries: int = 50
) -> np.ndarray:
    """
    Muestra valores >0 desde varias distribuciones.
    Soporta: uniform, loguniform, lognormal, gamma, exponential, normal_pos (normal truncada a >0).
    """
    dist = dist.lower()

    if dist == "uniform":
        low = params.get("low", 0.0)
        high = params["high"]
        x = rng.uniform(low, high, size=size)

    elif dist == "loguniform":
        # params: low, high (en espacio lineal)
        low = params["low"]
        high = params["high"]
        x = np.exp(rng.uniform(np.log(low), np.log(high), size=size))

    elif dist == "lognormal":
        # params: mean, sigma (en espacio log)
        mean = params.get("mean", 0.0)
        sigma = params.get("sigma", 1.0)
        x = rng.lognormal(mean, sigma, size=size)

    elif dist == "gamma":
        # params: shape (k), scale (theta)
        shape = params["shape"]
        scale = params.get("scale", 1.0)
        x = rng.gamma(shape, scale, size=size)

    elif dist == "exponential":
        # params: scale (1/lambda)
        scale = params.get("scale", 1.0)
        x = rng.exponential(scale, size=size)

    elif dist == "normal_pos":
        # params: loc, scale, min_pos
        loc = params.get("loc", 0.0)
        scale = params.get("scale", 1.0)
        min_pos = params.get("min_pos", 1e-12)
        x = rng.normal(loc, scale, size=size)
        tries = 0
        while np.any(x <= min_pos) and tries < max_tries:
            mask = x <= min_pos
            x[mask] = rng.normal(loc, scale, size=np.sum(mask))
            tries += 1
        x = np.maximum(x, min_pos)

    else:
        raise ValueError(f"Distribución no soportada: {dist}")

    # Evitar ceros exactos por robustez numérica
    min_pos = params.get("min_pos", 1e-12)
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
    p_connect: float = 1.0,          # probabilidad de que exista enlace i<-j (i!=j)
    allow_self: bool = False,        # normalmente False
    # Márgenes de estabilidad / robustez
    diag_margin: float = 0.0,        # añade un extra a la diagonal: Kjj -= diag_margin
    # Entrada/salida
    input_index: int = 0,
    output_index: int = 0,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Dict[str, Any], np.random.Generator]:
    """
    Genera K Metzler N×N estable sin 'shift' a posteriori, usando construcción compartimental:
      - K_ij >= 0 para i!=j (transferencias)
      - K_jj = -(k0_j + sum_{i!=j} K_ij) - diag_margin

    Devuelve: K, B, C, V, rates, rng
    """
    if N < 1:
        raise ValueError("N debe ser >= 1")

    if rng is None:
        rng = np.random.default_rng(seed)

    k_params = {} if k_params is None else dict(k_params)
    k0_params = {} if k0_params is None else dict(k0_params)
    V_params = {} if V_params is None else dict(V_params)

    # Defaults razonables si el usuario no los pasa
    if k_dist == "uniform" and ("high" not in k_params):
        k_params.setdefault("low", 0.01)
        k_params.setdefault("high", 0.4)

    if k0_dist == "uniform" and ("high" not in k0_params):
        k0_params.setdefault("low", 0.02)
        k0_params.setdefault("high", 0.6)

    if V_dist == "uniform" and ("high" not in V_params):
        V_params.setdefault("low", 5.0)
        V_params.setdefault("high", 30.0)

    # Muestrear eliminaciones k0_j > 0
    k0 = _sample_positive(rng, k0_dist, size=(N,), params=k0_params)

    # Construir off-diagonal con sparsity controlada por p_connect
    K = np.zeros((N, N), dtype=float)
    mask = rng.random((N, N)) < p_connect
    if not allow_self:
        np.fill_diagonal(mask, False)

    # Para cada (i,j) con i!=j y mask=True, muestrear K_ij
    num_edges = int(np.sum(mask))
    if num_edges > 0:
        vals = _sample_positive(rng, k_dist, size=(num_edges,), params=k_params)
        K[mask] = vals

    # Diagonal por balance: K_jj = -(k0_j + sum_{i!=j} K_ij) - diag_margin
    col_out = np.sum(K, axis=0)  # suma por columnas (salidas desde j hacia i)
    diag = -(k0 + col_out) - float(diag_margin)
    np.fill_diagonal(K, diag)

    # B y C
    if not (0 <= input_index < N):
        raise ValueError("input_index fuera de rango")
    if not (0 <= output_index < N):
        raise ValueError("output_index fuera de rango")

    B = np.zeros((N, 1), dtype=float)
    B[input_index, 0] = 1.0

    V = _sample_positive(rng, V_dist, size=(N,), params=V_params)

    C = np.zeros((1, N), dtype=float)
    C[0, output_index] = 1.0 / V[output_index]

    rates = {
        "N": N,
        "k0": k0,                 # eliminaciones por compartimento (vector)
        "p_connect": p_connect,
        "k_dist": k_dist,
        "k_params": k_params,
        "k0_dist": k0_dist,
        "k0_params": k0_params,
        "V_dist": V_dist,
        "V_params": V_params,
        "diag_margin": diag_margin,
        "input_index": input_index,
        "output_index": output_index,
        # opcional: guardar off-diagonal mask para reproducir estructura
        "mask_offdiag": mask,
    }

    return K, B, C, V, rates, rng
