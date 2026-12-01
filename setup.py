"""Project-specific data projection for the setuptools wheel build."""

import json
import tomllib
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildPy(build_py):
    def run(self) -> None:
        super().run()
        source = Path(__file__).with_name("pyproject.toml")
        data = tomllib.loads(source.read_text(encoding="utf-8"))
        metadata = {key: data["project"][key] for key in ("name", "version", "description")}
        metadata["version_date"] = data["tool"]["my-project"]["version-date"]
        output = Path(self.build_lib) / "core" / "_product.json"
        output.write_text(json.dumps(metadata, sort_keys=True) + "\n", encoding="utf-8")


setup(cmdclass={"build_py": BuildPy})
