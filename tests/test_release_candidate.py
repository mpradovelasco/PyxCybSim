from zipfile import ZipFile

import pytest

from tools.agent._common import AgentToolError
from tools.agent.build_release_candidate import extract_frozen, sha256

pytestmark = pytest.mark.sandbox


def test_extract_frozen_uses_verified_payload_in_a_new_tree(tmp_path):
    archive = tmp_path / "candidate.zip"
    with ZipFile(archive, "w") as zipped:
        zipped.writestr("portable/app/data.txt", b"reviewed bytes")
    staging = tmp_path / "staging"

    with pytest.raises(AgentToolError, match="does not match"):
        extract_frozen(archive, "0" * 64, staging)
    assert not staging.exists()
    payload = extract_frozen(archive, sha256(archive), staging)
    assert (payload / "app/data.txt").read_bytes() == b"reviewed bytes"
    with pytest.raises(FileExistsError):
        extract_frozen(archive, sha256(archive), staging)


@pytest.mark.parametrize(
    "name", ["portable/../escape", "portable/app//data", "portable/app/AUX.txt",
             "portable/app/DATA.txt", "next/app/data.txt"],
)
def test_extract_frozen_rejects_ambiguous_windows_layouts(tmp_path, name):
    archive = tmp_path / "candidate.zip"
    with ZipFile(archive, "w") as zipped:
        zipped.writestr("portable/app/data.txt", "first")
        zipped.writestr(name, "second")
    staging = tmp_path / "staging"

    with pytest.raises(AgentToolError):
        extract_frozen(archive, sha256(archive), staging)
    assert not staging.exists()
