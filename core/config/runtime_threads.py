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

:func:`apply_thread_policy` sets each recognised thread control to one thread
unless the user has already set it. A pool is sized once, when its library
initialises, so the policy must run before NumPy (and with it OpenBLAS) is
first imported. The distributed runtime calls it from its generated
``sitecustomize.py`` (``packaging/build_portable.py``), which every D1/D2
interpreter imports at startup, before any product or user code: the
Workbench, generated runners and notebooks run with that interpreter,
``python -m pip``, and spawned multiprocessing or joblib workers. Child
processes also inherit the resulting environment.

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


def apply_thread_policy(environ: MutableMapping[str, str] | None = None) -> dict[str, str]:
    """Default every unset thread control to one thread; never override the user.

    A control the user set to a non-blank value is left exactly as it is,
    including ``"0"``, which explicitly asks the library for its own default. A
    blank value counts as unset: OpenBLAS reads it as no limit (measured: a
    blank ``OPENBLAS_NUM_THREADS`` or ``OMP_NUM_THREADS`` still starts one thread
    per logical CPU), so keeping it would keep the unbounded pool. Returns the
    controls this call set, so a caller can report them.
    """

    env = os.environ if environ is None else environ
    applied: dict[str, str] = {}
    for name in THREAD_CONTROLS:
        if not env.get(name, "").strip():
            env[name] = DEFAULT_THREADS
            applied[name] = DEFAULT_THREADS
    return applied


__all__ = ["DEFAULT_THREADS", "THREAD_CONTROLS", "apply_thread_policy"]
