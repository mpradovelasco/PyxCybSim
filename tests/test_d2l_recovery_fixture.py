"""Contract tests for the offline D2-L recovery inputs."""

from zipfile import ZipFile

import pytest

from tests.fixtures.d2l_recovery.freeze import CORRECTED_TASK_SHA256, PROJECT_HASHES, digest, freeze

pytestmark = pytest.mark.sandbox


def test_d2l_recovery_freeze_preserves_project_and_creates_distinct_task(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    manifest = freeze(first)
    assert manifest == freeze(second)
    assert manifest["task_sha256"] == CORRECTED_TASK_SHA256 != manifest["previous_task_sha256"]
    archive = first / "d2l-recovery-project.zip"
    assert archive.read_bytes() == (second / archive.name).read_bytes()
    assert digest(archive.read_bytes()) == manifest["project_zip_sha256"]
    with ZipFile(archive) as package:
        assert len(package.namelist()) == len(PROJECT_HASHES)
        assert {name: digest(package.read(name)) for name in package.namelist()} == PROJECT_HASHES
