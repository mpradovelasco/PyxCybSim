# PyxCybSim/modules_py/clean.py
"""
PyxCybSim - utilidades de limpieza de objetos

Incluye:
- detect_frontend(): heurística para inferir Spyder/Jupyter/IPython/Python.
- clean_space(): limpieza segura del namespace (Spyder/Jupyter/IPython).

Diseño:
- En IPython (Spyder/Jupyter): limpia ip.user_ns.
- En Python "puro": limpia globals() del llamador.
- full=False: borra solo "datos" (no funciones/clases/módulos) y mantiene internals críticos de IPython/Spyder.
- full=True : borra casi todo salvo internals críticos + utilidades.
"""

from __future__ import annotations

import inspect
import os
import sys
import types
from typing import Any, Dict, Iterable, Literal, Set, Tuple


Frontend = Literal["spyder", "jupyter", "ipython", "python"]


def _get_ipython_instance():
    """Devuelve la instancia de IPython si existe; si no, None."""
    try:
        return get_ipython()  # type: ignore[name-defined]
    except Exception:
        return None


def detect_frontend() -> Frontend:
    """
    Intenta inferir el frontend actual:
    - 'spyder': consola IPython de Spyder
    - 'jupyter': kernel ipykernel (JupyterLab/Notebook)
    - 'ipython': IPython fuera de Spyder/Jupyter
    - 'python' : intérprete estándar sin IPython
    """
    ip = _get_ipython_instance()
    if ip is None:
        return "python"

    # Spyder: marca interna típica en user_ns
    try:
        ns = getattr(ip, "user_ns", {}) or {}
        if "__spyder_builtins__" in ns:
            return "spyder"
    except Exception:
        pass

    # Spyder: variables de entorno frecuentes
    if (
        "SPYDER_ARGS" in os.environ
        or "SPYDER_PARENT_PID" in os.environ
        or os.environ.get("SPYDER") == "True"
    ):
        return "spyder"

    # Jupyter/ipykernel
    if "ipykernel" in sys.modules or "jupyter_client" in sys.modules:
        return "jupyter"

    # Heurística adicional (puede variar según versión)
    try:
        cfg = getattr(ip, "config", {})
        if "IPKernelApp" in cfg:
            return "jupyter"
    except Exception:
        pass

    return "ipython"


def _caller_globals() -> Dict[str, Any]:
    """
    globals() del frame que llamó a clean_space (no el del módulo general.py).
    Útil en Python "puro" (sin IPython), donde no hay user_ns.
    """
    frame = inspect.currentframe()
    if frame is None:
        return globals()

    # frame: _caller_globals -> f_back: _caller_globals caller (clean_space internals)
    # Subimos hasta el llamador externo de clean_space.
    fb = frame.f_back
    fbb = fb.f_back if fb is not None else None
    fbbb = fbb.f_back if fbb is not None else None
    return fbbb.f_globals if fbbb is not None else globals()


def _select_namespace() -> Tuple[Dict[str, Any], Frontend]:
    """
    Selecciona el namespace donde aplicar el borrado:
    - IPython: ip.user_ns
    - Python puro: globals() del llamador
    """
    ip = _get_ipython_instance()
    fe = detect_frontend()

    if ip is not None:
        try:
            ns = ip.user_ns  # type: ignore[attr-defined]
            if isinstance(ns, dict):
                return ns, fe
        except Exception:
            pass

    return _caller_globals(), fe


def clean_space(full: bool = False, keep: Iterable[str] = ()) -> int:
    """
    Limpia el espacio de trabajo de forma segura (Spyder/Jupyter/IPython).

    Parámetros
    ----------
    full : bool
        - False: borra principalmente variables de datos; conserva funciones, clases y módulos.
        - True : borra casi todo salvo nombres críticos de sistema y los indicados en keep.
    keep : iterable[str]
        Nombres adicionales a conservar (strings).

    Returns
    -------
    int
        Número de símbolos eliminados (mejor esfuerzo).
    """
    ns, fe = _select_namespace()

    # Lista mínima y estable (incluye internals IPython necesarios para no romper displayhook/historial)
    protected_always: Set[str] = {
        # --- Python core ---
        "__name__",
        "__file__",
        "__doc__",
        "__package__",
        "__loader__",
        "__spec__",
        "__builtins__",

        # --- IPython API básica ---
        "get_ipython",
        "exit",
        "quit",

        # --- IPython internals (CRÍTICOS) ---
        "_oh",              # output history dict (evita KeyError en displayhook)
        "_ih",              # input history list
        "_i", "_ii", "_iii",  # últimos inputs
        "In",
        "Out",
        "_",
        "__",
        "___",

        # --- Spyder ---
        "__spyder_builtins__",

        # --- Mantener utilidades del módulo ---
        "clean_space",
        "detect_frontend",

        # --- Extras del usuario ---
        *tuple(keep),
    }

    protected: Set[str] = set(protected_always)

    if not full:
        # Conserva también funciones, clases y módulos; se borran "datos".
        for name, obj in list(ns.items()):
            try:
                if callable(obj) or isinstance(obj, (type, types.ModuleType)):
                    protected.add(name)
            except Exception:
                # Si la introspección falla, mejor no tocar ese símbolo.
                protected.add(name)

    removed = 0
    for name in list(ns.keys()):
        if name in protected:
            continue
        try:
            del ns[name]
            removed += 1
        except Exception:
            # Nombres no borrables / read-only / proxies
            pass

    mode = "COMPLETO" if full else "SELECTIVO (solo datos)"
    print(f"Espacio de trabajo limpio → MODO {mode} | frontend={fe} | eliminados: {removed}")
    return removed



