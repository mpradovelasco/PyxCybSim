"""
metrics.vdis.py
Métricas Vss y Vz para sistemas LTI generales 3-comp y extensión con depot (4º estado).
"""
from __future__ import annotations
import numpy as np
from numpy.linalg import eig, solve

from ownSetting.units import strip_units_array, is_quantity  # is_quantity = duck-typing

def _as_2d_col(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        return x.reshape(-1, 1)
    return x

def _as_2d_row(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        return x.reshape(1, -1)
    return x

def _sanitize_KBC(K, B=None, C=None):
    K = np.asarray(strip_units_array(K), dtype=float)
    if K.ndim != 2 or K.shape[0] != K.shape[1]:
        raise ValueError("K must be a square (n,n) array")
    out = [K]
    if B is not None:
        B = np.asarray(strip_units_array(B), dtype=float)
        B = _as_2d_col(B) if B.ndim == 1 else B
        if B.shape[0] != K.shape[0]:
            raise ValueError("B has incompatible shape with K")
        out.append(B)
    if C is not None:
        C = np.asarray(strip_units_array(C), dtype=float)
        C = _as_2d_row(C)
        if C.shape[1] != K.shape[0]:
            raise ValueError("C has incompatible shape with K")
        out.append(C)
    return tuple(out)


def Vss_general(
    K: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    *,
    u: np.ndarray | None = None,
    j: int | None = None,
    eps: float = 1e-12
) -> float:
    """
    Vss para un sistema LTI estable en espacio de estados:
        x'(t) = K x(t) + B u(t)
        y(t)  = C x(t)          (salida escalar)
    Definición (direccional):
        Vss(u) = (1^T (-K^{-1}) B û) / (C (-K^{-1}) B û),
        con û = u / ||u||_2
    Caso canal (entrada unitaria en el canal j):
        Vss_channel(j) = Vss(u = e_j)
    Parámetros
    ----------
    K : (n,n) ndarray
        Matriz del sistema (debe ser Hurwitz/estable para que exista K^{-1} y las métricas sean finitas).
        Puede ser una K “extendida” que incluya un depot (p.ej., absorción oral) siempre que el sistema
        completo sea estable. En ese caso, B y C deben ser coherentes con la definición de entrada/salida
        deseada (p.ej., salida = concentración en central).
    B : (n,m) ndarray o (n,) ndarray
        Matriz de entrada. Si se pasa (n,), se interpreta como (n,1).
    C : (1,n) ndarray o (n,) ndarray
        Matriz de salida escalar. Si se pasa (n,), se interpreta como (1,n).
    u : (m,1) ndarray o (m,) ndarray, opcional
        Vector de entrada real (define la dirección). Se normaliza internamente.
    j : int, opcional
        Índice 0-based del canal de entrada (construye û = e_j).
    eps : float
        Umbral numérico.
    Restricciones
    -------------
    - Debe proporcionarse exactamente uno de {u, j}.
    - C debe ser (1,n) (salida escalar).
    Retorna
    -------
    float
        Valor de Vss.
    """
    K, B, C = _sanitize_KBC(K, B, C)
    n, m = B.shape

    # Dirección uhat
    if u is None:
        if j is None:
            j = 0
        if not (0 <= j < m):
            raise ValueError(f"j must satisfy 0 <= j < {m}")
        uhat = np.zeros((m, 1), dtype=float)
        uhat[j, 0] = 1.0
    else:
        u = np.asarray(strip_units_array(u), dtype=float)
        u = _as_2d_col(u)
        if u.shape != (m, 1):
            raise ValueError(f"u must have shape (m,1) with m={m}")
        nu = float(np.linalg.norm(u, ord=2))
        if nu <= eps:
            raise ValueError("u has (near) zero norm; direction undefined")
        uhat = u / nu
    # Computa -K^{-1} (B uhat) sin invertir K
    w = B @ uhat                      # (n,1)
    x = solve(K, w)                   # K x = w  -> x = K^{-1} w
    g = -x                            # g = -K^{-1} w

    num = float((np.ones((1, n)) @ g).item())
    den = float((C @ g).item())
    if abs(den) <= eps:
        raise ZeroDivisionError("Denominator is (near) zero")
    return num / den


def Vss_channel(
    K: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
    j: int | None = None,
    *,
    eps: float = 1e-12
    ) -> float:
    """
    Wrapper: Vss_channel(j) = Vss_general(..., j=j).
    Uso:
        Vss_j = Vss_channel(K, B, C, j=0)
    """
    return Vss_general(K, B, C, j=j, eps=eps)


def Vz_no_flip(
    K: np.ndarray,
    Vc: float,
    *,
    central_idx: int = 1,   # 1-based dentro del sistema PK
    eps: float = 1e-12,
    imag_tol: float = 1e-10,
    ) -> float:
    """
    Sin flip-flop (eliminación terminal; no hay depot o ka > lambda_z del núcleo).
    Se asume salida plasmática:
        c_p = A_c / Vc
    donde A_c es el estado "central" (parametrizable).
    Para el modo terminal (lambda_z), con autovector derecho v_z:
        Vz = (A_tot / c_p) = Vc * (1^T v_z) / (e_c^T v_z)
    Selección de lambda_z:
        lambda_z = mínima tasa de decaimiento positiva (lam = -Re(w) > 0),
        priorizando autovalores casi reales si es posible.
    Devuelve
    --------
    Vz : float
        Volumen terminal del sistema PK.
        Emplea las mismas unidades usadas por Vc.
    """
    # Elimina unidades de Vc si las lleva
    Vc = float(strip_units_array(Vc))
    if not np.isfinite(Vc) or Vc <= 0:
        raise ValueError("Vc debe ser finito y > 0.")
    # Sanitiza K (y unidades si aplica)
    (K,) = _sanitize_KBC(K)
    if K.shape[0] < 1:
        raise ValueError("K debe tener al menos dimensión 1.")
    n = K.shape[0]
    # central_idx es 1-based
    c = int(central_idx) - 1
    if c < 0 or c >= n:
        raise ValueError(f"central_idx fuera de rango. Debe estar en [1, {n}].")

    # Autovalores/autovectores del sistema PK (sin depot)
    w, V = eig(K)          # w: autovalores, V: autovectores (columnas)
    lam = -w.real          # tasas de decaimiento
    # Candidatos físicos: lam > 0 y (si es posible) autovalor casi real
    mask = (lam > eps) & (np.abs(w.imag) <= imag_tol)
    if not np.any(mask):
        mask = (lam > eps)
    if not np.any(mask):
        raise ValueError("No positive decay rates found (system may be unstable)")
    idxs = np.where(mask)[0] # Como el primer y único array (elemento de la tupla devuelta)
    idx = idxs[np.argmin(lam[idxs])]   # lambda_z = mínima positiva
    v = V[:, idx].real                 # usamos parte real (debería ser real si el modo es real)
    # Fija signo positivo como criterio para vz pero no afecta a Vz (tenemos libertad sobre la escala de eigvec)
    if v[c] < 0:
        v = -v
    den = float(v[c])
    if not np.isfinite(den) or abs(den) <= eps:
        raise ValueError("Denominador v_z[central] ~ 0: no se puede calcular Vz de forma estable.")
    num = float(np.sum(v))
    if not np.isfinite(num):
        raise ValueError("Numerador no finito al sumar v_z.")

    Vz = Vc * (num / den)
    if not np.isfinite(Vz) or Vz <= 0:
        raise ValueError(f"Vz no físico o no finito: Vz={Vz}. Revisa convención de signos/estructura.")
    return Vz


def Vz_flip_from_extended(
    K_ext: np.ndarray,
    Vc: float,
    *,
    central_idx: int = 1,  # 1-based dentro del sistema PK (sin depot)
    eps: float = 1e-12,
    rcond: float = 1e-12,
    check_structure: bool = True,
) -> float:
    """
    Flip-flop (ka domina) usando la propiedad (E2), con depot único al FINAL:
        A_ext = [A_sys; A_d]
        dA_sys/dt = K A_sys + k_a1 * A_d * e_c
        dA_d/dt   = -ka * A_d
    Se asume salida plasmática:
        c_p = A_c / Vc
    donde A_c es el estado "central" dentro del sistema PK.
    Propiedad (E2):
        v_sys ∝ (K + ka I)^(-1) e_c
    Entonces:
        Vz = Vc * (1^T v_sys) / (e_c^T v_sys)
           = Vc * sum(w) / w[c]
    donde:
        w = (K + ka I)^(-1) e_c
    Parámetros
    ----------
    K_ext : (n+1, n+1) ndarray
        Matriz extendida, depot al final.
    Vc : float
        Volumen central para convertir A_c -> c_p = A_c/Vc.
    central_idx : int, default=1
        Índice 1-based del compartimento central dentro de A_sys.
        (Por defecto 1 => el primer estado del sistema PK.)
    eps : float
        Tolerancia numérica.
    rcond : float
        Tolerancia para lstsq/pinv.
    check_structure : bool
        Verificación suave de estructura del depot.
    Devuelve
    --------
    Vz : float
        Volumen terminal del sistema PK (sin incluir depot).
        Emplea las mismas unidades usadas por Vc.
     Nota: se llama a _sanitize_KBC para:
      - convertir a float
      - validar forma cuadrada
      - strip_units_array si existieran unidades en K_ext
    """
    # Elimina unidades de Vc si las lleva
    Vc = float(strip_units_array(Vc))
    if not np.isfinite(Vc) or Vc <= 0:
        raise ValueError("Vc debe ser finito y > 0.")
    # Sanitiza K_ext (y unidades si aplica)
    (K_ext,) = _sanitize_KBC(K_ext)
    if K_ext.shape[0] < 2:
        raise ValueError("K_ext debe tener al menos dimensión 2 (1 PK + 1 depot).")
    if not np.isfinite(Vc) or Vc <= 0:
        raise ValueError("Vc debe ser finito y > 0.")

    n_ext = K_ext.shape[0]
    n_sys = n_ext - 1
    # central_idx es 1-based (solo dentro del sistema PK)
    c = int(central_idx) - 1
    if c < 0 or c >= n_sys:
        raise ValueError(f"central_idx fuera de rango. Debe estar en [1, {n_sys}].")

    # Extrae bloques asumiendo depot al final
    K = K_ext[:n_sys, :n_sys]
    ka = -float(K_ext[-1, -1])  # porque dAd/dt = -ka Ad
    if not np.isfinite(ka) or ka <= eps:
        raise ValueError(f"ka inválido extraído de K_ext[-1,-1]: ka={ka}")
    
    if check_structure:
        # Última fila debería ser ~ [0 ... 0  -ka]
        last_row = K_ext[-1, :]
        if np.linalg.norm(last_row[:-1], ord=np.inf) > 1e-8 * max(1.0, abs(last_row[-1])):
            raise ValueError(
             "Estructura inesperada: la última fila no parece corresponder a un depot al final "
             "(debería ser ~0 excepto el último elemento)."
            )
    # w = (K + ka I)^(-1) e_c
    A = K + ka * np.eye(n_sys)
    e_c = np.zeros((n_sys,), dtype=float)
    e_c[c] = 1.0
    # Resolución robusta de A w = e_c
    try:
        w = np.linalg.solve(A, e_c)  
    except np.linalg.LinAlgError:
        w = np.linalg.lstsq(A, e_c, rcond=rcond)[0] # Si falla da la solución de mínima norma
    den = float(w[c])
    # Si ha fallado pese a todo (mal condicionamiento, etc), calculamos pseudo inversa 
    if not np.isfinite(den) or abs(den) <= eps:
        w = (np.linalg.pinv(A, rcond=rcond) @ e_c)
        den = float(w[c])
        if not np.isfinite(den) or abs(den) <= eps:
            raise ValueError("Denominador w[central] ~ 0: no se puede calcular Vz de forma estable.")

    # Calculo final
    num = float(np.sum(w))
    if not np.isfinite(num):
        raise ValueError("Numerador no finito al sumar w.")
    Vz = Vc * (num / den)
    if not np.isfinite(Vz) or Vz <= 0:
        raise ValueError(f"Vz no físico o no finito: Vz={Vz}. Revisa convención de signos/estructura.")

    return Vz


def _convert_quantity_array(Q, target_unit):
    """
    Convierte un array (dtype object) de pint quantities a target_unit.
    Si no es object/Quantity, lo devuelve tal cual.
    """
    arr = np.asarray(Q)
    if arr.size == 0:
        return arr
    if arr.dtype == object and is_quantity(arr.flat[0]):
        return np.asarray([q.to(target_unit) for q in arr.flat], dtype=object).reshape(arr.shape)
    if is_quantity(Q):
        return Q.to(target_unit)
    return Q


def detect_flipflop(K_core, ka, *, rate_unit=None, eps=1e-12) -> bool:
    """
    Output
     Boolean, ka, lambdamin (equal units)
     Boolean =True si hay flip-flop: ka < lambda_z(core), comparando en la MISMA unidad.
    Regla:
      - Si rate_unit is None:
          * Si K_core y ka son magnitudes (sin unidades): se asume misma unidad implícita.
          * Si ambos son Quantities: se convierte K_core a la unidad de ka.
          * Si hay mezcla Quantity/no-Quantity: error (ambigüedad).
      - Si rate_unit is not None:
          convierte las Quantities disponibles a rate_unit; lo numérico se asume ya en rate_unit.
    """
    K_arr = np.asarray(K_core)

    K_has_units = ((K_arr.dtype == object and K_arr.size > 0 and is_quantity(K_arr.flat[0])) or 
        is_quantity(K_core))
    ka_has_units = is_quantity(ka)

    if rate_unit is None:
        # (A) Ambos sin unidades: usar magnitudes directamente
        if (not K_has_units) and (not ka_has_units):
            K_core_u = K_core
            ka_u = ka
        # (B) Ambos con unidades: convertir K_core a unidades de ka
        elif K_has_units and ka_has_units:
            target = ka.units
            K_core_u = _convert_quantity_array(K_core, target)
            ka_u = ka
        # (C) Mezcla: ambigüedad
        else:
            raise TypeError(
                "rate_unit is None but inputs mix Quantity and non-Quantity. "
                "Provide rate_unit (e.g. 1/ureg.hour) or pass both with units."
            )
    else:
        # Convertir Quantities a rate_unit; lo demás se asume ya en rate_unit
        K_core_u = _convert_quantity_array(K_core, rate_unit)
        ka_u = ka.to(rate_unit) if ka_has_units else ka

    # Strip a magnitudes (floats)
    K_num = np.asarray(strip_units_array(K_core_u), dtype=float)
    ka_num = float(strip_units_array(ka_u))

    # Autovalores de K (tasas = -Re(λ))
    w, _ = eig(K_num)
    lam = -w.real
    lam_pos = lam[lam > eps]
    if lam_pos.size == 0:
        raise ValueError("Core system has no positive decay rates (may be unstable).")

    return (ka_num < float(np.min(lam_pos))), ka_num, float(np.min(lam_pos))
    

def AUC_AUMC_impulse_spectral(K: np.ndarray, B: np.ndarray, C: np.ndarray):
    """
    Devuelve (AUC, AUMC) de la respuesta a impulso del sistema (para y = C A), usando 
    algebra matricial.
    AUC  = C (-K^{-1}) B
    AUMC = C (K^{-2}) B = C (K^{-1}(K^{-1}B))
    """
    K, B, C = _sanitize_KBC(K, B, C)

    X = solve(K, B)          # K X = B  -> X = K^{-1} B
    AUC = float((C @ (-X)).item())

    Y = solve(K, X)          # Y = K^{-1} X = K^{-2} B
    AUMC = float((C @ Y).item())

    return AUC, AUMC


