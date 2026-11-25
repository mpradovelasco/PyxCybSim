"""Create an editable project from the shipped fixed-dose LTI example."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from core.config import paths
from core.models_py.specs.generation import generate_model_module
from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec

from .workbench_config_service import ensure_workbench_config


_MODEL = Path("models/models_py/two_comp_depot.modelspec")
_EXPERIMENT = Path("experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec")
_COPY_MODEL_NAME = "TwoCompDepotWorkingCopy"
_COPY_MODEL = _MODEL.with_name("two_comp_depot_working_copy.modelspec")
_COPY_MODULE = "models.models_py.two_comp_depot_working_copy"


@dataclass(frozen=True)
class ExampleSources:
    model: Path
    experiment: Path


@dataclass(frozen=True)
class ExampleWorkingCopy:
    root: Path
    sources: ExampleSources


def installed_example_sources() -> ExampleSources | None:
    """Locate the pair in the running payload, including D1 and D2."""
    if paths.installation_root() is None:
        return None
    distribution = paths.distribution_root().resolve()
    sources = ExampleSources(distribution / _MODEL, distribution / _EXPERIMENT)
    for source in (sources.model, sources.experiment):
        if not source.is_file() or source.resolve() != source:
            return None
    return sources


def create_installed_example_working_copy(parent: Path) -> ExampleWorkingCopy:
    """Create fresh declarations and a generated module under a chosen folder.

    The only source edits are the model name and the experiment's module
    reference. Code generation and structural validation run without importing
    executable model code into the Workbench.
    """
    original = installed_example_sources()
    if original is None:
        raise ValueError("The installed LTI example sources are unavailable.")
    parent = parent.resolve(strict=True)
    installation = paths.installation_tree_root()
    if installation is None or parent.is_relative_to(installation.resolve()):
        raise ValueError("Choose a working-copy folder outside the product installation.")

    model = original.model.read_bytes()
    experiment = original.experiment.read_bytes()
    model_text = _replace_binding(
        model, rb"(?m)^MODEL: TwoCompDepot(?=\r?$)", f"MODEL: {_COPY_MODEL_NAME}"
    )
    experiment_text = _replace_binding(
        experiment,
        rb"(?m)^module: models\.models_py\.two_comp_depot(?=\r?$)",
        f"module: {_COPY_MODULE}",
    )

    if os.name == "nt":
        from .credential_host_windows import create_private_project_directory

        root = parent / f"PyxCybSim-LTI-{uuid4().hex[:12]}"
        create_private_project_directory(root)
    else:
        root = Path(tempfile.mkdtemp(prefix="PyxCybSim-LTI-", dir=parent))
    sources = ExampleSources(root / _COPY_MODEL, root / _EXPERIMENT)
    try:
        for path, content in ((sources.model, model_text), (sources.experiment, experiment_text)):
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(content)
        spec = parse_experiment_spec_file(sources.experiment)
        report = validate_experiment_spec(spec)
        if not report.ok or spec.model is None or spec.model.module != _COPY_MODULE:
            raise ValueError("The copied experiment's declaration or model reference is invalid.")

        generated = generate_model_module(sources.model, display_root=root)
        if generated.output_path != sources.model.with_suffix(".py"):
            raise ValueError("The copied model generated an unexpected module name.")
        # Scientific tools under MXC discover the project through this marker.
        # The Workbench's private state directory is outside their readable scope.
        with (root / "pyproject.toml").open("x", encoding="utf-8") as stream:
            stream.write("# PyxCybSim project root for model and experiment sources.\n")
        config = ensure_workbench_config(root, explicit_project_root=True)
        if not config.loaded:
            raise ValueError("Unable to mark the working copy as a PyxCybSim project.")
        receipt = {
            "model": _source_receipt(original.model, model, _COPY_MODEL),
            "experiment": _source_receipt(original.experiment, experiment, _EXPERIMENT),
        }
        with (root / ".pyxcybsim" / "working_copy.json").open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, indent=2)
            stream.write("\n")
    except (OSError, ValueError, RuntimeError):
        # Only remove the fresh directory we created, never the selected parent.
        if root.resolve().parent == parent:
            shutil.rmtree(root, ignore_errors=True)
        raise
    return ExampleWorkingCopy(root, sources)


def _replace_binding(original: bytes, pattern: bytes, replacement: str) -> bytes:
    updated, count = re.subn(pattern, replacement.encode("utf-8"), original)
    if count != 1:
        raise ValueError("The installed LTI example's model declaration or binding changed.")
    return updated


def _source_receipt(original: Path, content: bytes, relative_copy: Path) -> dict[str, str]:
    return {
        "installed_source": str(original),
        "installed_sha256": sha256(content).hexdigest(),
        "editable_source": relative_copy.as_posix(),
    }
