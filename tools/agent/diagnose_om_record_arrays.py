"""Isolate record-array code generation without CybSim or PyxCybSim runtime.

Diagnostic toy only; no scientific model or publication output. Use the
canonical run_monitored.py wrapper and a fresh --output-dir for every run.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from OMPython import OMCSessionZMQ


SOURCE = """within;
package RecordArrayAliasProbe
  type Species = enumeration(A, B);
  record Prop
    replaceable type Chemical = enumeration(:);
    parameter Chemical ch = Chemical(1);
    parameter Real value = 1;
  end Prop;
  record DataProp = Prop(redeclare type Chemical = Species);
  constant DataProp data[2] = {DataProp(ch=Species.A, value=2),
                              DataProp(ch=Species.B, value=3)};
  function loadProps
    replaceable type Chemical = enumeration(:);
    input LocalProp values[:];
    output Real total;
  protected
    record LocalProp = Prop(redeclare type Chemical = Chemical);
  algorithm
    total := sum(values[i].value for i in 1:size(values, 1));
  end loadProps;
  model M
    final record ModelProp = Prop(redeclare type Chemical = Species);
    final function localLoad = loadProps(redeclare type Chemical = Species);
    parameter ModelProp table[:] = data;
    parameter Real total(fixed=false);
    Real y;
  initial equation
    total = localLoad(table);
  equation
    y = total;
  end M;
end RecordArrayAliasProbe;
"""


def main() -> int:
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = output / "RecordArrayAliasProbe.mo"
    source.write_text(SOURCE, encoding="utf-8")
    report = {"compiler_options": [], "status": "FAILED", "commands": []}
    session = OMCSessionZMQ()
    try:
        expressions = [
            "getVersion()",
            f'cd("{output.as_posix()}")',
            f'loadFile("{source.as_posix()}")',
            "checkModel(RecordArrayAliasProbe.M)",
            "simulate(RecordArrayAliasProbe.M, startTime=0, stopTime=1, numberOfIntervals=1)",
        ]
        result = None
        for expression in expressions:
            print(expression, flush=True)
            try:
                result = session.sendExpression(expression)
                report["commands"].append({"expression": expression, "result": result})
            except Exception as exc:
                report["commands"].append({"expression": expression, "error": str(exc)})
                break
        if isinstance(result, dict) and result.get("resultFile"):
            value = session.sendExpression(f'val(total, 1, "{Path(result["resultFile"]).as_posix()}")')
            report["total"] = value
            report["status"] = "PASSED" if value == 5 else "UNEXPECTED_RESULT"
    finally:
        session.sendExpression("quit()")
        (output / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(f"STATUS={report['status']}")
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
