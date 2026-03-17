import nbformat
from nbformat.validator import normalize
from pathlib import Path

def normalize_nb(path):
    nb = nbformat.read(path, as_version=4)
    _, changes = normalize(nb)
    if changes:
        nbformat.write(nb, path)
        print(f"Normalized: {path}")
    else:
        print(f"OK: {path}")

for p in Path(".").rglob("*.ipynb"):
    normalize_nb(p)