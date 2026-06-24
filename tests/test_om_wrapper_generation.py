from __future__ import annotations

from pathlib import Path

import pytest

from core.models_mo.om_wrapper_registry import OMWrapperResultMapping
from core.models_mo.wrapper_generation import (
    OMCombiTimeTableWrapperGenerationSpec,
    OMWrapperGenerationError,
    WRAPPER_GENERATOR_VERSION,
    generate_combitimetable_wrapper_package,
    render_combitimetable_wrapper_package,
)


pytestmark = pytest.mark.sandbox


def _spec(**kwargs) -> OMCombiTimeTableWrapperGenerationSpec:
    params = {
        "spec_id": "generated.table_signal",
        "wrapper_class": "GeneratedTableWrappers.TableSignal",
        "table_name": "u_in",
        "columns": (2,),
        "provenance": {"source": "unit-test"},
    }
    params.update(kwargs)
    return OMCombiTimeTableWrapperGenerationSpec(**params)


def test_rendered_combitimetable_wrapper_package_is_deterministic() -> None:
    spec = _spec()

    first = render_combitimetable_wrapper_package(spec)
    second = render_combitimetable_wrapper_package(spec)

    assert first == second
    assert first.startswith("within;\n\npackage GeneratedTableWrappers\n")
    assert "Modelica.Blocks.Sources.CombiTimeTable table(" in first
    assert "fileName=inputFileName" in first
    assert "tableName=inputTableName" in first
    assert "columns={2}" in first
    assert "y = table.y[1];" in first
    assert "lambda" not in first
    assert "raw_modelica" not in first


def test_generate_combitimetable_wrapper_package_records_manifest_and_checksum(
    tmp_path: Path,
) -> None:
    spec = _spec()

    artifact = generate_combitimetable_wrapper_package(
        spec,
        output_root=tmp_path,
    )

    assert artifact.generator_version == WRAPPER_GENERATOR_VERSION
    assert artifact.generated_wrapper is True
    assert artifact.generated_modelica_source is True
    assert artifact.modelica_source_modified is False
    assert artifact.wrapper_source_path == (
        tmp_path / "GeneratedTableWrappers" / "package.mo"
    )
    assert artifact.manifest_path == (
        tmp_path / "GeneratedTableWrappers" / "package.manifest.json"
    )
    assert artifact.wrapper_source_path.is_file()
    assert artifact.manifest_path.is_file()
    assert artifact.checksum_sha256

    metadata = artifact.to_metadata()

    assert metadata["generated_wrapper"] is True
    assert metadata["generated_modelica_source"] is True
    assert metadata["modelica_source_modified"] is False
    assert metadata["source_spec"]["wrapper_class"] == (
        "GeneratedTableWrappers.TableSignal"
    )
    assert metadata["source_spec"]["file_parameter_name"] == "inputFileName"
    assert metadata["source_spec"]["table_name_parameter_name"] == "inputTableName"
    assert metadata["source_spec"]["columns"] == [2]
    assert metadata["provenance"]["existing_modelica_source_modified"] is False
    assert artifact.manifest_path.read_text(encoding="utf-8").endswith("\n")


def test_generate_combitimetable_wrapper_package_is_idempotent_for_same_content(
    tmp_path: Path,
) -> None:
    spec = _spec()

    first = generate_combitimetable_wrapper_package(spec, output_root=tmp_path)
    source_before = first.wrapper_source_path.read_text(encoding="utf-8")
    manifest_before = first.manifest_path.read_text(encoding="utf-8")
    second = generate_combitimetable_wrapper_package(spec, output_root=tmp_path)

    assert second.checksum_sha256 == first.checksum_sha256
    assert second.wrapper_source_path.read_text(encoding="utf-8") == source_before
    assert second.manifest_path.read_text(encoding="utf-8") == manifest_before


def test_generation_refuses_to_rewrite_different_existing_artifact(
    tmp_path: Path,
) -> None:
    spec = _spec()
    package_dir = tmp_path / "GeneratedTableWrappers"
    package_dir.mkdir()
    package_path = package_dir / "package.mo"
    package_path.write_text("existing source\n", encoding="utf-8")

    with pytest.raises(OMWrapperGenerationError, match="different content"):
        generate_combitimetable_wrapper_package(spec, output_root=tmp_path)

    assert package_path.read_text(encoding="utf-8") == "existing source\n"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"wrapper_class": "Bad"}, "two-part"),
        ({"wrapper_class": "Bad.Package.Model"}, "two-part"),
        ({"wrapper_class": "Bad-Package.Model"}, "Modelica reference"),
        ({"file_parameter_name": "bad.name"}, "Modelica identifier"),
        ({"table_name_parameter_name": "bad name"}, "Modelica identifier"),
        ({"table_component_name": "bad-name"}, "Modelica identifier"),
        ({"output_variable": "y[1]"}, "Modelica identifier"),
        ({"table_name": "bad name"}, "Modelica identifier"),
        ({"columns": (1,)}, "data-column index"),
        ({"columns": (2, 3)}, "exactly one"),
        ({"interpolation": "linear"}, "unsupported interpolation"),
        ({"extrapolation": "error"}, "unsupported extrapolation"),
    ],
)
def test_generation_spec_rejects_invalid_structured_inputs(kwargs, message) -> None:
    with pytest.raises(OMWrapperGenerationError, match=message):
        _spec(**kwargs)


def test_generation_spec_rejects_raw_modelica_like_result_mapping() -> None:
    with pytest.raises(OMWrapperGenerationError, match="target the generated"):
        _spec(
            result_mappings=(
                OMWrapperResultMapping("table.y[1]", output_alias="table_y"),
            ),
        )


def test_generation_rejects_path_escape_before_writing(tmp_path: Path) -> None:
    with pytest.raises(OMWrapperGenerationError, match="must not contain"):
        _spec(relative_package_dir=Path("..") / "escape")

    assert not any(tmp_path.iterdir())


def test_generation_rejects_file_output_root_before_writing(tmp_path: Path) -> None:
    output_root = tmp_path / "not-a-directory"
    output_root.write_text("file", encoding="utf-8")

    with pytest.raises(OMWrapperGenerationError, match="not a directory"):
        generate_combitimetable_wrapper_package(_spec(), output_root=output_root)

    assert output_root.read_text(encoding="utf-8") == "file"


def test_generation_allows_controlled_relative_package_dir(tmp_path: Path) -> None:
    spec = _spec(relative_package_dir=Path("reviewed") / "Wrappers")

    artifact = generate_combitimetable_wrapper_package(spec, output_root=tmp_path)

    assert artifact.wrapper_source_path == (
        tmp_path / "reviewed" / "Wrappers" / "package.mo"
    )
    assert artifact.wrapper_source_path.is_file()
