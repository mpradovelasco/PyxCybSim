"""Measure bounded Unicode/JSON materialization; no provider or filesystem reads."""

from __future__ import annotations

import json
import platform
import sys
import time
import tracemalloc


def main():
    print(f"interpreter={sys.executable}; platform={platform.platform()}")
    for count in (96_000, 512_000):
        for name, seed in (("ascii", "PK parameter 12 mg/L\n"),
                           ("unicode", "μ 漢 😀 12 mg/L\n"),
                           ("escaped", '\\"\t\n12 mg/L')):
            tracemalloc.start()
            started = time.perf_counter()
            text = (seed * (count // len(seed) + 1))[:count]
            raw = text.encode("utf-8")
            decoded = raw.decode("utf-8")
            task = json.dumps({"context": decoded}, ensure_ascii=False)
            native = json.dumps({"messages": [{"role": "user", "content": task}]}, ensure_ascii=False)
            wire = native.encode("utf-8")
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(json.dumps(dict(kind=name, characters=count, raw_bytes=len(raw),
                serialized_bytes=len(wire), peak_bytes=peak,
                seconds=round(time.perf_counter() - started, 4))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
