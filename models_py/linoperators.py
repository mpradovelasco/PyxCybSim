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
    

def make_rhs(
    K: Optional[np.ndarray] = None,
    B: Optional[np.ndarray] = None,
    u: Any = 0.0,
    *,
    rhs_user: Optional[Callable[..., np.ndarray]] = None,
    additive: bool = False,
    rhs_user_kwargs: Optional[dict[str, Any]] = None,
    eps: float = 1e-12,
) -> Callable[[np.ndarray, float], np.ndarray]:
    """
    Fábrica (wrapper) de RHS compatible con scipy.integrate.odeint, sin usar args.
    Modos
    -----
    1) rhs_user is None
         dA/dt = K A + B u(t)              (requiere K y B)
    2) rhs_user is not None, additive=False (default)
         dA/dt = rhs_user(A, t, u(t), ...) (NO requiere K ni B)
    3) rhs_user is not None, additive=True
         dA/dt = K A + B u(t) + rhs_user(A, t, u(t), ...) (requiere K y B)
    Convenciones
    ------------
    - state/A se trata como vector 1D (n,) (odeint lo espera así).
    - K: (n,n) si se usa (modos 1 y 3)
    - B: (n,m) si se usa (modos 1 y 3); si se pasa (n,), se interpreta como (n,1)
    - u:
        * callable: u(t) -> (m,) o (m,1)  [solo se valida longitud si se conoce m]
        * o vector constante: (m,) o (m,1)
    - rhs_user (opcional):
        * callable: rhs_user(A, t, u_t, **rhs_user_kwargs) -> (n,)
    Notas
    -----
    - Los chequeos de K, B y dimensionalidad de u se hacen una sola vez cuando procede.
    - Si m no es conocido (modo 2), u(t) se normaliza a vector 1D sin validar longitud.
    - Si rhs_user se proporciona, se valida que devuelve un vector de longitud n
      (o de longitud len(state) si n no está fijado por K).

    Ejemplos de uso
    ---------------
    # ------------------------------------------------------------
    # Caso 1) rhs_user general (existe y NO es aditiva): NO K, NO B
    # ------------------------------------------------------------
    # Ejemplo: cinética 1D no lineal (logística con entrada externa)
    #   dA/dt = r A (1 - A/Kcap) + u(t)
    def u_of_t(t: float) -> float:
        return 0.2 if t < 5.0 else 0.0
    
    def rhs_user_general(A: np.ndarray, t: float, u_t: np.ndarray, *, r: float, Kcap: float) -> np.ndarray:
        # A: (n,), aquí n=1
        A0 = max(A[0], 0.0)
        du = np.zeros_like(A)
        du[0] = r * A0 * (1.0 - A0 / Kcap) + float(u_t[0])
        return du
    
    rhs1 = make_rhs(
        u=lambda t: np.array([u_of_t(t)]),         # u(t) -> (m,) con m=1
        rhs_user=rhs_user_general,
        additive=False,
        rhs_user_kwargs={"r": 1.2, "Kcap": 10.0},
    )
    
    t = np.linspace(0.0, 20.0, 400)
    A0 = np.array([0.5])
    A_t = odeint(rhs1, A0, t)   # devuelve (len(t), n)
    
    # ------------------------------------------------------------
    # Caso 2) rhs_user aditivo: K,B + (lineal + no lineal)
    # ------------------------------------------------------------
    # Ejemplo PK 2-comp con eliminación lineal + saturación adicional en central
    #   dA/dt = K A + B u(t) + nl(A,t)
    # nl: -Vmax*A1/(Km+A1) en el compartimento central
    k10, k12, k21 = 0.4, 0.8, 0.5
    K = np.array([[-(k10 + k12),  k21],
                  [ k12,         -k21]], dtype=float)
    
    B = np.array([[1.0],         # entrada solo al central
                  [0.0]], dtype=float)
    
    def u_bolus_like(t: float) -> float:
        # aproximación de “bolo” como pulso muy corto
        return 50.0 if t < 0.1 else 0.0
    
    def rhs_user_add(A: np.ndarray, t: float, u_t: np.ndarray, *, Vmax: float, Km: float) -> np.ndarray:
        A1 = max(A[0], 0.0)
        nl = np.zeros_like(A)
        nl[0] = -Vmax * A1 / (Km + A1)
        return nl
    
    rhs2 = make_rhs(
        K=K,
        B=B,
        u=lambda t: np.array([u_bolus_like(t)]),   # m=1
        rhs_user=rhs_user_add,
        additive=True,
        rhs_user_kwargs={"Vmax": 2.0, "Km": 20.0},
    )
    
    t2 = np.linspace(0.0, 24.0, 800)
    A0_2 = np.array([0.0, 0.0])
    A_t2 = odeint(rhs2, A0_2, t2)
    
    """
    # --- flags ---
    needs_linear = (rhs_user is None) or bool(additive)
    # --- normalización / chequeos (solo si procede) ---
    if needs_linear:
        if K is None or B is None:
            raise ValueError("K and B are required when rhs_user is None or additive=True")
        K = np.asarray(strip_units_array(K), dtype=float)
        B = np.asarray(strip_units_array(B), dtype=float)
        n = K.shape[0]
        if K.shape != (n, n):
            raise ValueError("K must be (n,n)")
        if B.ndim == 1:
            B = B.reshape(n, 1)
        if B.shape[0] != n:
            raise ValueError("B must have shape (n,m)")
        m = B.shape[1]
    else:
        # modo 2: no se requieren K/B; n y m se determinan en runtime
        n = None
        m = None
    if rhs_user is not None and not callable(rhs_user):
        raise TypeError("rhs_user must be callable or None")
    if rhs_user_kwargs is None:
        rhs_user_kwargs = {}
    if not isinstance(rhs_user_kwargs, dict):
        raise TypeError("rhs_user_kwargs must be a dict or None")

    # --- preparar u_eval(t) ---
    if callable(u):
        def u_eval(t: float) -> np.ndarray:
            u_t = np.asarray(strip_units_array(u(t)), dtype=float).reshape(-1)
            if m is not None and u_t.shape[0] != m:
                raise ValueError(f"u(t) must have length m={m}")
            return u_t
    else:
        u0 = np.asarray(strip_units_array(u), dtype=float).reshape(-1)
        if m is not None and u0.shape[0] != m:
            raise ValueError(f"u must have length m={m}")
        def u_eval(t: float) -> np.ndarray:
            return u0

    # --- preparar operador f(A,t) ---
    if rhs_user is None:
        # modo 1
        assert K is not None and B is not None  # es redundante pero ayuda en doc.
        def f(A: np.ndarray, t: float) -> np.ndarray:
            return K @ A + (B @ u_eval(t)).reshape(-1)
    elif additive:
        # modo 3
        assert K is not None and B is not None and n is not None  # por needs_linear
        def f(A: np.ndarray, t: float) -> np.ndarray:
            u_t = u_eval(t)
            lin = (K @ A + (B @ u_t).reshape(-1))
            nl = np.asarray(
                strip_units_array(rhs_user(A, t, u_t, **rhs_user_kwargs)),
                dtype=float
            ).reshape(-1)
            if nl.shape[0] != n:
                raise ValueError("rhs_user must return shape (n,)")
            return lin + nl
    else:
        # modo 2 (sin K/B)
        def f(A: np.ndarray, t: float) -> np.ndarray:
            u_t = u_eval(t)
            out = np.asarray(
                strip_units_array(rhs_user(A, t, u_t, **rhs_user_kwargs)),  # type: ignore[misc]
                dtype=float
            ).reshape(-1)
            if out.shape[0] != A.shape[0]:
                raise ValueError("rhs_user must return shape (n,), with n = len(state)")
            return out

    # --- rhs final ---
    def rhs(state: np.ndarray, t: float) -> np.ndarray:
        A = np.asarray(strip_units_array(state), dtype=float).reshape(-1)
        if n is not None and A.shape[0] != n:
            raise ValueError("state length must match K dimension")
        return f(A, t)

    return rhs


