"""
models_py.linoperators
=====================

Operadores lineales (LTI) usados en los modelos Python del proyecto.

Este módulo proporciona utilidades para sistemas lineales continuos en espacio de estados
con entrada discreta (muestreada) y salida escalar:

    x'(t) = K x(t) + B u(t)
    y(t)  = C x(t)

donde:
- K ∈ R^{n×n} es la matriz del sistema (habitualmente Hurwitz/estable en PK).
- B ∈ R^{n×m} define m canales de entrada (m ≥ 1).
- C ∈ R^{1×n} define una salida escalar (una combinación lineal del estado).
- u(t) ∈ R^{m} es el vector de entradas.

Contenido principal
-------------------
1) lti_convolve_discrete:
   Evalúa la convolución causal discreta (aprox.) para salida escalar
   asumiendo u(t) "zero-order hold" (ZOH) en cada intervalo de muestreo.

2) dAdtpkmodel:
   Función derivada compatible con scipy.integrate.odeint para integrar la dinámica
   de estados con m entradas, admitiendo u como vector constante o callable u(t).

Convenciones de formas (NumPy)
------------------------------
- Vector 1D: shape (n,)  → longitud n (sin orientación fila/columna).
- Columna explícita: (n,1)
- Fila explícita: (1,n)

En este módulo:
- state / x / A se maneja como (n,) para odeint.
- u(t) se maneja como (m,) y B como (n,m).
- C debe ser (1,n) (este módulo devuelve y escalar).

Ejemplos habituales de uso
--------------------------

A) Convolución discreta (entrada muestreada, salida escalar)
    import numpy as np
    from models_py.linoperators import lti_convolve_discrete

    # K: (n,n), B: (n,m), C: (1,n)
    t = np.linspace(0.0, 72.0, 1441)          # horas, por ejemplo
    u = np.zeros((len(t), 1))
    u[0, 0] = 100.0 / (t[1] - t[0])           # pulso equivalente de dosis (ZOH)

    y = lti_convolve_discrete(K, B, C, t, u)  # y: (len(t),)

B) Integración con odeint (entrada como callable)
    import numpy as np
    from scipy.integrate import odeint
    from models_py.linoperators import dAdtpkmodel

    def u_of_t(t):
        # devuelve (m,) o (m,1)
        return np.array([100.0]) if t < 0.01 else np.array([0.0])

    A0 = np.zeros(n)
    t = np.linspace(0.0, 72.0, 2000)
    A = odeint(dAdtpkmodel, A0, t, args=(K, B, u_of_t))     # A: (len(t), n)

Notas numéricas
---------------
- lti_convolve_discrete implementa una referencia O(N_time^2); es adecuada para grids moderados.
- Para grids muy largos, conviene FFT (si K diagonalizable y discretización uniforme) o recursiones.
"""

from __future__ import annotations
from typing import Any, Dict, Callable, Optional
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
    """
    Convolución causal discreta (salida escalar) para un sistema LTI continuo:

        y(t) = ∫_0^t C e^{K(t-τ)} B u(τ) dτ

    Aproximación numérica:
    - Se asume que u(t) es constante por intervalos (ZOH):
        u(τ) ≈ u[k] para τ ∈ [t[k], t[k+1])
    - Regla del rectángulo izquierdo:
        y(t[i]) ≈ Σ_{k=0}^{i-1} (C e^{K(t[i]-t[k])} B u[k]) Δt[k]

    Parámetros
    ----------
    K : (n,n) ndarray
        Matriz del sistema (tiempo continuo).
    B : (n,m) ndarray o (n,) ndarray
        Matriz de entrada (m canales). Si se pasa (n,), se interpreta como (n,1).
    C : (1,n) ndarray o (n,) ndarray
        Matriz de salida para salida escalar. Si se pasa (n,), se interpreta como (1,n).
        Restricción: C debe ser de una sola fila (1,n).
    t : array-like (len(t),)
        Grid temporal (monótono no decreciente). Habitual: t[0]=0.
        Puede venir con unidades; se normaliza con strip_units_array.
    u : array-like
        Señal de entrada muestreada, alineada con t:
        - Si u es (len(t),), se interpreta como (len(t),1) (m=1).
        - Si u es (len(t),m), m debe coincidir con B.shape[1].
        - Puede venir con unidades; se normaliza con strip_units_array.

    Retorna
    -------
    y : (len(t),) ndarray
        Muestras de salida escalar.

    Errores comunes
    --------------
    - Si C no es (1,n): este operador no soporta múltiples salidas.
    - Si u no tiene len(t) en el primer eje, o su número de columnas no coincide con m.

    Complejidad
    -----------
    O(len(t)^2) evaluaciones de expm; usar para series temporales moderadas.
    """
    t = np.asarray(strip_units_array(t), dtype=float).ravel()
    u = np.asarray(strip_units_array(u), dtype=float)

    if t.ndim != 1:
        raise ValueError("t must be a 1D array.")
    if t.size == 0:
        return np.array([], dtype=float)
    if t.size == 1:
        return np.zeros_like(t, dtype=float)
    if np.any(np.diff(t) < 0):
        raise ValueError("t must be nondecreasing.")

    # C como fila (1,n)
    C = np.asarray(strip_units_array(C), dtype=float)
    if C.ndim == 1:
        C = C.reshape(1, -1)
    if C.shape[0] != 1:
        raise ValueError("This implementation assumes C has shape (1,n).")

    # B como (n,m)
    B = np.asarray(strip_units_array(B), dtype=float)
    if B.ndim == 1:
        B = B.reshape(-1, 1)

    # K como (n,n)
    K = np.asarray(strip_units_array(K), dtype=float)
    n = K.shape[0]
    if K.shape != (n, n):
        raise ValueError("K must be (n,n)")
    if B.shape[0] != n:
        raise ValueError("B must have n rows")
    if C.shape[1] != n:
        raise ValueError("C must have n columns")

    m = B.shape[1]

    # u como (len(t), m)
    if u.ndim == 1:
        if u.shape[0] != t.shape[0]:
            raise ValueError("u must have the same length as t.")
        u = u.reshape(-1, 1)
    else:
        if u.shape[0] != t.shape[0]:
            raise ValueError("u must have shape (len(t), m)")
        if u.shape[1] != m:
            raise ValueError(f"u must have m={m} columns to match B")

    dt = np.zeros_like(t, dtype=float)
    dt[:-1] = np.diff(t)

    y = np.zeros_like(t, dtype=float)

    for i, ti in enumerate(t):
        acc = 0.0
        for j in range(i):
            tau = ti - t[j]
            H = expm(K * tau) @ B
            acc += ((C @ H) @ u[j].reshape(m, 1)).item() * dt[j]
        y[i] = acc

    return y

def one_u(u, *, ord=2, eps=1e-12):
    """
    Devuelve el vector unitario (m,1) en la dirección de u (m,1),
    tal que:  ||u|| * one_u(u) = u  (si ||u||>0).

    Entonces: B @ (||u|| * one_u(u)) == B @ u.

    Parámetros
    ----------
    u : array-like, shape (m,1) o (m,)
    ord : orden de norma (por defecto 2)
    eps : umbral para evitar división por cero

    Retorna
    -------
    uhat : ndarray, shape (m,1), ||uhat||=1 si ||u||>eps, si no vector cero.
    """
    u = np.asarray(strip_units_array(u), dtype=float)
    if u.ndim == 1:
        u = u.reshape(-1, 1)
    if u.shape[1] != 1:
        raise ValueError("u must be (m,1) or (m,)")

    norm_u = float(np.linalg.norm(u, ord=ord))
    if norm_u <= eps:
        return np.zeros_like(u)

    return u / norm_u
    

def is_hurwitz(K: np.ndarray, tol: float = 1e-12) -> bool:
    """
    Devuelve  true si la matriz K es Hurwitz (estable).
    """
    K = np.asarray(strip_units_array(K), dtype=float)
    w = np.linalg.eigvals(K)
    return np.all(np.real(w) < -tol)
    

def make_rhs(K: np.ndarray, B: np.ndarray, u: Any, *, eps: float = 1e-12) -> Callable[[np.ndarray, float], np.ndarray]:
    """
    Fábrica (wrapper) de RHS compatible con scipy.integrate.odeint, sin usar args:
        dA/dt = K A + B u(t)
    Convenciones
    ------------
    - state/A se trata como vector 1D (n,) (odeint lo espera así).
    - K: (n,n)
    - B: (n,m) (si se pasa (n,), se interpreta como (n,1))
    - u:
        * callable: u(t) -> (m,) o (m,1)
        * o vector constante: (m,) o (m,1)
    Uso típico (odeint)
    -------------------
    from scipy.integrate import odeint

    def u_of_t(t):
        return np.array([D_rate]) if t < 0.01 else np.array([0.0])

    rhs = make_rhs(K, B, u_of_t)
    A = odeint(rhs, A0, t_grid)

    Retorna
    -------
    rhs : callable
        Función rhs(state, t) -> (n,) ndarray.

    Notas
    -----
    - Los chequeos de K, B y dimensionalidad de u se hacen una sola vez (preparación).
    - Solo se valida el tamaño de u(t) en runtime cuando u es callable (por seguridad).
    """
    # --- normalización / chequeos (una sola vez) ---
    K = np.asarray(strip_units_array(K), dtype=float)
    B = np.asarray(strip_units_array(B), dtype=float)

    n = K.shape[0]
    if K.shape != (n, n):
        raise ValueError("K must be (n,n)")

    if B.ndim == 1:
        B = B.reshape(n, 1)
    if B.shape[0] != n:
        raise ValueError("B must have shape (n,m) with same n as K")

    m = B.shape[1]

    # --- preparar u ---
    if callable(u):
        def rhs(state: np.ndarray, t: float) -> np.ndarray:
            A = np.asarray(strip_units_array(state), dtype=float).reshape(-1)
            if A.shape[0] != n:
                raise ValueError("state length must match K dimension")

            u_t = np.asarray(strip_units_array(u(t)), dtype=float).reshape(-1)
            if u_t.shape[0] != m:
                raise ValueError(f"u(t) must have length m={m} (got {u_t.shape[0]})")

            return K @ A + B @ u_t

    else:
        u0 = np.asarray(strip_units_array(u), dtype=float).reshape(-1)
        if u0.shape[0] != m:
            raise ValueError(f"u must have length m={m} (got {u0.shape[0]})")

        def rhs(state: np.ndarray, t: float) -> np.ndarray:
            A = np.asarray(strip_units_array(state), dtype=float).reshape(-1)
            if A.shape[0] != n:
                raise ValueError("state length must match K dimension")
            return K @ A + B @ u0

    return rhs

