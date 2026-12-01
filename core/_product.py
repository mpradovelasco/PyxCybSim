"""Identity of the PyxCybSim product containing this module."""

import json
import tomllib
from importlib.resources import files
from pathlib import Path
from types import MappingProxyType


def _read_product_metadata() -> dict[str, str]:
    # Wheels carry a projection of pyproject.toml in the same package as this code.
    packaged = files("core").joinpath("_product.json")
    try:
        return json.loads(packaged.read_text(encoding="utf-8"))
    except FileNotFoundError:
        pass

    source = Path(__file__).resolve().parents[1] / "pyproject.toml"
    try:
        data = tomllib.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    project = data.get("project", {})
    if project.get("name") != "PyxCybSim":
        return {}
    return {
        "name": project["name"],
        "version": project["version"],
        "description": project["description"],
        "version_date": data["tool"]["my-project"]["version-date"],
    }


PRODUCT_METADATA = MappingProxyType(_read_product_metadata())
