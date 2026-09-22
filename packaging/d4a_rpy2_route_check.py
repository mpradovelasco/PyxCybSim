"""Report the D4a R/rpy2 state of an installed PyxCybSim, at one point in time.

Phase 4 requires proving the optional rpy2 route end to end on a machine with R:
R absent -> R present without the bridge -> R present with the bridge, the last
step reached only by the user's own explicit action, never by the installer.
This prints which of the three canonical states the product reports, and the
facts behind it, so the transition can be evidenced at each stage.

Run with the *installed product's own* interpreter, which is the runtime the
documented post-installation command targets:

    "<installation>\\python\\python.exe" d4a_rpy2_route_check.py --stage after-r
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.executable).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", required=True,
                        help="label for this observation, e.g. before-r / after-r / after-rpy2")
    parser.add_argument("--expect-state", default=None,
                        help="fail unless the reported R state equals this")
    parser.add_argument("--smoke", action="store_true",
                        help="also exercise the bridge: evaluate an expression in R")
    args = parser.parse_args()

    from core.runtime_detection import (
        R_STATE_FULL,
        R_STATE_NO_RUNTIME,
        R_STATE_RUNTIME_WITHOUT_BRIDGE,
        detect_r_state,
    )

    print("=" * 70)
    print(f"D4a R/rpy2 route -- stage: {args.stage}")
    print("=" * 70)
    print(f"installation : {ROOT}")
    print(f"interpreter  : {sys.executable}")
    print(f"Rscript on PATH : {shutil.which('Rscript')}")
    print(f"RSCRIPT env var : {os.environ.get('RSCRIPT')}")

    have_pip = importlib.util.find_spec("pip") is not None
    have_rpy2 = importlib.util.find_spec("rpy2") is not None
    print(f"pip importable by this runtime : {have_pip}")
    print(f"rpy2 importable by this runtime: {have_rpy2}")
    if have_rpy2:
        spec = importlib.util.find_spec("rpy2")
        print(f"  rpy2 origin : {spec.origin}")

    state, status = detect_r_state()
    print()
    print(f"REPORTED STATE : {state}")
    print(f"  available    : {status.available}")
    print(f"  detail       : {status.detail!r}")
    print(f"  remediation  : {status.remediation!r}")
    known = {R_STATE_NO_RUNTIME, R_STATE_RUNTIME_WITHOUT_BRIDGE, R_STATE_FULL}
    if state not in known:
        print(f"[FAIL] unrecognised state {state!r}")
        return 1

    ok = True
    if args.expect_state and state != args.expect_state:
        print(f"[FAIL] expected {args.expect_state!r}, got {state!r}")
        ok = False
    else:
        print(f"[PASS] state is {state}")

    if args.smoke:
        print()
        print("--- bounded R bridge smoke ---")
        try:
            import rpy2.robjects as ro
            value = ro.r("1 + 1")[0]
            version = ro.r("R.version.string")[0]
            print(f"[PASS] rpy2 evaluated 1+1 in R = {value}; {version}")
        except Exception as exc:
            print(f"[FAIL] bridge smoke: {type(exc).__name__}: {exc}")
            ok = False

    print()
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
