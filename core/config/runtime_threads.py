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

:func:`apply_thread_policy` sets every recognised thread control: to the
user's own thread count where there is one, to the count the library would
have inherited from a fallback the user set, and to one thread otherwise. A
pool is sized once, when its library initialises, so the policy must run before
NumPy (and with it OpenBLAS) is first imported. The distributed runtime calls it
from its generated ``sitecustomize.py`` (``packaging/build_portable.py``),
which every D1/D2 interpreter imports at startup, before any product or user
code: the Workbench, generated runners and notebooks run with that interpreter,
``python -m pip``, and spawned multiprocessing or joblib workers. Every child
process inherits the resulting environment.

Every control is always set, never left for a library to resolve. joblib fills
any thread variable it finds unset in its workers with ``cpu_count() //
n_jobs``, and OpenBLAS reads ``OPENBLAS_NUM_THREADS`` before its fallbacks, so an
unset control would reopen the unbounded pool in every joblib worker.

This module is loaded at interpreter startup, so it imports nothing beyond the
standard library.
"""

from __future__ import annotations

import os
import re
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
#: OMP_NUM_THREADS. When the user chose one of these fallbacks, the library's own
#: control is set to that count, so the choice takes effect exactly as the
#: library would have applied it.
FALLBACKS: dict[str, tuple[str, ...]] = {
    "OPENBLAS_NUM_THREADS": ("GOTO_NUM_THREADS", "OMP_NUM_THREADS"),
    "MKL_NUM_THREADS": ("OMP_NUM_THREADS",),
    "NUMEXPR_NUM_THREADS": ("OMP_NUM_THREADS",),
    "OMP_NUM_THREADS": (),
}

# OpenBLAS parses these variables with atoi(): optional leading whitespace and
# sign, then decimal digits, and anything after them is ignored ("4,1" reads as
# 4). ASCII digits only -- str.isdigit() also accepts characters int() rejects.
_LEADING_COUNT = re.compile(r"\s*\+?([0-9]+)")


def thread_count(value: str | None) -> int | None:
    """The thread count ``value`` asks for, read as OpenBLAS reads it, or None.

    A value is a thread count when it starts with a positive whole number:
    ``"4"``, ``" 4 "``, ``"+4"`` and ``"4,1"`` (OpenMP nesting syntax) all ask
    OpenBLAS for 4. A blank value, ``0``, a negative number, or text that does not
    start with a number is not a count: OpenBLAS reads each as "not set" and
    falls back to one thread per logical CPU (measured for a blank value and
    ``0``).

    The user's own value is kept verbatim, and the shipped MSVC OpenMP runtime
    (``vcomp140``) is stricter than OpenBLAS: it honours only an optionally
    signed whole number (``"4"``, ``"+4"``, ``"007"``) and reads other forms
    (``"4,1"``, ``"2.5"``, ``" 4"``) as "use every CPU" (measured). That was its
    behaviour before this policy too; the user documentation therefore
    recommends a plain whole number.
    """

    match = _LEADING_COUNT.match(value or "")
    if match is None:
        return None
    count = int(match.group(1))
    return count if count > 0 else None


def is_thread_count(value: str | None) -> bool:
    """True when ``value`` asks for a positive thread count (see :func:`thread_count`)."""

    return thread_count(value) is not None


def apply_thread_policy(environ: MutableMapping[str, str] | None = None) -> dict[str, str]:
    """Set every recognised thread control; never override the user's choice.

    A control the user set to a thread count is left exactly as it is. A
    control without one is set to the count its library would have taken from
    a fallback the user set (see :data:`FALLBACKS`), and to one thread when
    there is none. Decisions are made from the user's settings before this call
    changes anything. Returns the controls this call set, so a caller can report
    them.
    """

    env = os.environ if environ is None else environ
    names = {*THREAD_CONTROLS, *(name for chain in FALLBACKS.values() for name in chain)}
    chosen = {name: thread_count(env.get(name)) for name in names}
    applied: dict[str, str] = {}
    for name in THREAD_CONTROLS:
        if chosen[name] is not None:
            continue
        inherited = next((chosen[fallback] for fallback in FALLBACKS[name]
                          if chosen[fallback] is not None), None)
        value = str(inherited) if inherited is not None else DEFAULT_THREADS
        env[name] = value
        applied[name] = value
    return applied


__all__ = [
    "DEFAULT_THREADS",
    "FALLBACKS",
    "THREAD_CONTROLS",
    "apply_thread_policy",
    "is_thread_count",
    "thread_count",
]
