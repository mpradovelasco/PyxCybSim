"""Bounded native thread pools for every PyxCybSim process.

PyxCybSim parallelises at the process level (joblib and multiprocessing
runners), and the PK matrices it works with are small. A BLAS or OpenMP pool of
one thread per logical CPU in *each* process is therefore unnecessary,
oversubscribes the machine as soon as several workers run, and is expensive:
on Windows the OpenBLAS runtime commits a buffer of about 123 MiB per pool
thread as soon as NumPy is imported. Measured on a 24-thread machine with the
D1 runtime: about 2970 MiB committed by ``import numpy`` alone, against 17 MiB
with one thread. Two such processes exhausted the commit limit of a clean
4 GB, 24-CPU Windows guest during D2-P0 (2026-09-24), and OpenBLAS aborted the
second.

:func:`apply_thread_policy` bounds each recognised thread control to one
thread unless the user has chosen a thread count. A pool is sized once, when
its library initialises, so the policy must run before NumPy (and with it
OpenBLAS) is first imported. The distributed runtime calls it from its
generated ``sitecustomize.py`` (``packaging/build_portable.py``), which every
D1/D2 interpreter imports at startup, before any product or user code: the
Workbench, generated runners and notebooks run with that interpreter,
``python -m pip``, and spawned multiprocessing or joblib workers. Every child
process inherits the resulting environment.

This module is loaded at interpreter startup, so it imports nothing beyond the
standard library.
"""

from __future__ import annotations

import os
from collections.abc import MutableMapping

#: The thread controls PyxCybSim already recognises: the Simulation Manager
#: guidance and the tutorial notebooks set exactly these to one thread.
THREAD_CONTROLS: tuple[str, ...] = (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)

DEFAULT_THREADS = "1"

#: Where each library looks when its own control is not a thread count, in the
#: libraries' own order. OpenBLAS reads OPENBLAS_NUM_THREADS, then
#: GOTO_NUM_THREADS, then OMP_NUM_THREADS; MKL and NumExpr fall back to
#: OMP_NUM_THREADS. Defaulting a library's own control while the user has set
#: one of its fallbacks would silently override the user's choice, so the
#: library is left to read that fallback instead.
FALLBACKS: dict[str, tuple[str, ...]] = {
    "OPENBLAS_NUM_THREADS": ("GOTO_NUM_THREADS", "OMP_NUM_THREADS"),
    "MKL_NUM_THREADS": ("OMP_NUM_THREADS",),
    "NUMEXPR_NUM_THREADS": ("OMP_NUM_THREADS",),
    "OMP_NUM_THREADS": (),
}


def is_thread_count(value: str | None) -> bool:
    """True when ``value`` is a positive whole number, the only setting the
    libraries honour as a thread count.

    OpenBLAS reads a blank value, ``0`` or text as "not set" and falls back to
    one thread per logical CPU (measured), so such a value is not a choice the
    policy can keep: it would keep the unbounded pool.
    """

    text = (value or "").strip()
    return text.isdigit() and int(text) > 0


def apply_thread_policy(environ: MutableMapping[str, str] | None = None) -> dict[str, str]:
    """Bound every recognised thread control to one thread; never override the user.

    A control the user set to a thread count is left exactly as it is, and so
    is a library whose fallback control the user set (see :data:`FALLBACKS`),
    so the user's choice takes effect in the library. Every other recognised
    control -- unset, blank, ``0`` or text -- is set to one thread. Returns the
    controls this call set, so a caller can report them.
    """

    env = os.environ if environ is None else environ
    # Decide from what the user set, before this call changes anything, so a
    # default written for one control is never mistaken for a user's fallback.
    chosen = {name for name in {*THREAD_CONTROLS, *(f for fs in FALLBACKS.values() for f in fs)}
              if is_thread_count(env.get(name))}
    applied: dict[str, str] = {}
    for name in THREAD_CONTROLS:
        if name in chosen or chosen.intersection(FALLBACKS[name]):
            continue
        env[name] = DEFAULT_THREADS
        applied[name] = DEFAULT_THREADS
    return applied


__all__ = [
    "DEFAULT_THREADS",
    "FALLBACKS",
    "THREAD_CONTROLS",
    "apply_thread_policy",
    "is_thread_count",
]
