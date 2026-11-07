"""Run from a network-disabled Windows Sandbox using the embedded interpreter."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from gui.pyxcybsim_workbench.widgets import assistant_rendering as renderer


def main():
    assert not any(shutil.which(name) for name in ("node.exe", "conda.exe", "py.exe"))
    powershell = Path(os.environ["SYSTEMROOT"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    routes = subprocess.run(
        [str(powershell), "-NoProfile", "-NonInteractive", "-Command",
         "@(Get-NetRoute | Where-Object DestinationPrefix -in @('0.0.0.0/0','::/0')).Count"],
        capture_output=True, text=True, timeout=30, check=True,
    )
    assert routes.stdout.strip() == "0", routes.stdout
    source = "\n".join(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    result = renderer.render_answer(source, foreground="#202020", dpi=120, font_size=10)
    assert len(result.images) == 22 and not result.diagnostics, (len(result.images), result.diagnostics)
    app = Path(sys.executable).resolve().parents[1] / "app"
    assert Path(renderer.__file__).resolve().is_relative_to(app)
    rejected = renderer.render_answer(r"$\input{secret.tex}$ and $x_i$")
    assert rejected.diagnostics == ("math_unsupported_command",) and len(rejected.images) == 1
    print(json.dumps(dict(python=sys.executable, renderer=renderer.__file__, images=len(result.images),
                          default_routes=0, node=None, conda=None, directory=os.getcwd())))


if __name__ == "__main__":
    main()
