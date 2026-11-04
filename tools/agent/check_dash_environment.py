"""Reproducible F2 inventory and synthetic notebook fixture; never installs packages.

Execute the generated notebook with run_notebook.py in a disposable environment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from importlib import metadata
from pathlib import Path


def inventory():
    prefix = Path(sys.prefix).resolve()
    versions = {d.metadata["Name"].lower().replace("_", "-"): d.version for d in metadata.distributions()}
    tracked = list((prefix / "conda-meta").glob("*"))
    for folder in (prefix / "Lib" / "site-packages").glob("*.dist-info"):
        tracked.extend(folder / name for name in ("METADATA", "RECORD", "WHEEL", "INSTALLER", "direct_url.json"))
    hashes = {str(path.relative_to(prefix)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(tracked) if path.is_file()}
    return {"prefix": str(prefix), "executable": sys.executable, "versions": versions,
        "metadata_hashes": hashes}


def make_notebook(destination, kernel_root):
    import nbformat

    kernel = kernel_root / "kernels" / "f2-disposable"
    kernel.mkdir(parents=True, exist_ok=True)
    (kernel / "kernel.json").write_text(json.dumps({"argv": [sys.executable, "-m", "ipykernel_launcher",
        "-f", "{connection_file}"], "display_name": "F2 disposable only", "language": "python"}), encoding="utf-8")
    source = '''from pathlib import Path
import sys
import socket
import requests
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html, jupyter_dash

assert Path(sys.executable).resolve() == Path(EXPECTED_PYTHON).resolve()
assert jupyter_dash.active, "Native Dash must recognize this real IPython kernel"
figure = go.Figure(go.Scatter(x=[0, 1, 2], y=[0, 2, 1]))
figure.show(renderer="plotly_mimetype")
app = Dash(__name__)
app.layout = html.Div([dcc.Input(id="value", value="synthetic"),
    html.Div(id="echo"), dcc.Graph(id="plot", figure=figure)])
@app.callback(Output("echo", "children"), Input("value", "value"))
def echo(value):
    return "F2: " + value
with socket.socket() as probe:
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
app.run(jupyter_mode="inline", host="127.0.0.1", port=port, debug=False)
url = f"http://127.0.0.1:{port}"
session = requests.Session()
session.trust_env = False
assert session.get(url, timeout=10).status_code == 200
layout = session.get(url + "/_dash-layout", timeout=10)
assert layout.status_code == 200 and "synthetic" in layout.text
reply = session.post(url + "/_dash-update-component", timeout=10, json={
    "output": "echo.children", "outputs": {"id": "echo", "property": "children"},
    "inputs": [{"id": "value", "property": "value", "value": "checked"}],
    "state": [], "changedPropIds": ["value.value"]})
assert reply.status_code == 200 and reply.json()["response"]["echo"]["children"] == "F2: checked"
session.close()
print("F2_KERNEL_PYTHON=" + sys.executable)
print("F2_NATIVE_DASH_INLINE_HTTP_CALLBACK=PASS")
'''
    source = "EXPECTED_PYTHON = " + repr(sys.executable) + "\n" + source
    notebook = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(source)])
    notebook.metadata.kernelspec = {"name": "f2-disposable", "display_name": "F2 disposable only", "language": "python"}
    destination.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, destination)
    print("NOTEBOOK=" + str(destination))
    print("JUPYTER_PATH=" + str(kernel_root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inventory", "fixture", "verify"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--removed-package", help="Compare clone versions allowing only this package's removal.")
    parser.add_argument("--kernel-root", type=Path)
    args = parser.parse_args()
    if args.mode == "inventory":
        value = inventory()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(value, indent=2), encoding="utf-8")
        print("PREFIX=" + value["prefix"])
        print("PYTHON_VERSION=" + sys.version)
        print("VERSIONS=" + json.dumps({name: value["versions"].get(name) for name in
            ("dash", "plotly", "jupyterlab", "ipykernel", "jupyterlab-dash", "python")}, sort_keys=True))
        if args.compare:
            before = json.loads(args.compare.read_text(encoding="utf-8"))
            if args.removed_package:
                expected = dict(before["versions"])
                del expected[args.removed_package]
                assert value["prefix"] == before["prefix"] and value["versions"] == expected
                print("CLONE_PACKAGE_DELTA=ONLY_REMOVAL:" + args.removed_package)
            else:
                assert value == before, "Environment metadata changed"
                print("OPERATIVE_METADATA=UNCHANGED")
    elif args.mode == "fixture":
        if args.kernel_root is None:
            parser.error("fixture requires --kernel-root")
        make_notebook(args.output.resolve(), args.kernel_root.resolve())
    else:
        import nbformat
        notebook = nbformat.read(args.output, as_version=4)
        outputs = [output for cell in notebook.cells for output in cell.get("outputs", ())]
        assert all(output.output_type != "error" for output in outputs)
        data = [output.get("data", {}) for output in outputs]
        assert any("application/vnd.plotly.v1+json" in bundle for bundle in data), "Plotly MIME missing"
        assert any("iframe" in bundle.get("text/html", "").lower() for bundle in data), "Dash inline iframe missing"
        assert any("F2_NATIVE_DASH_INLINE_HTTP_CALLBACK=PASS" in output.get("text", "") for output in outputs)
        print("SAVED_NOTEBOOK_OUTPUTS=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
