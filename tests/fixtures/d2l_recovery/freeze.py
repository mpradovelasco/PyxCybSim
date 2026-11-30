"""Freeze the corrected P1 D2-L pilot inputs without touching its predecessor."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo

FIXTURE = Path(__file__).resolve().parent
ROOT = FIXTURE.parents[2]
PROJECT = {
    name: FIXTURE / name for name in (".gitignore", "README.md", "test_pilot.py")
}
PROJECT["fixture.experimentspec"] = ROOT / "experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec"
OLD_COMMAND = "-B -m unittest -v test_pilot.py"
NEW_COMMAND = "-B -m unittest discover -s . -p test_pilot.py -v"
ORIGINAL_TASK_SHA256 = "66df8d5142b114a951d857147ffc6deb7759a4435f8ed46ba72af2fcd9db8af7"
CORRECTED_TASK_SHA256 = "71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441"
PROJECT_HASHES = {
    ".gitignore": "338b64e0e784189dbef9ccb07389ca556ca98ac7085162d7e5beefcae7137831",
    "README.md": "2847c160d00e28c0f94e25146801adb776c8e79cddcabc8e8c4b11609876edf9",
    "fixture.experimentspec": "55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1",
    "test_pilot.py": "e1ff058a09e3bdd7190ce1dee97a885f9933c4e7e1a30de02798bf9c32aaeca4",
}
EXPECTED_README_SHA256 = "ee89b4d3a978dd550e306426a1914d114e3f11f4c6785596c3c4e080866d01cc"


def digest(data):
    return sha256(data).hexdigest()


def freeze(output):
    project = {name: path.read_bytes() for name, path in PROJECT.items()}
    task = (FIXTURE / "task.txt").read_bytes()
    if {name: digest(data) for name, data in project.items()} != PROJECT_HASHES:
        raise ValueError("D2-L project differs from the qualified synthetic baseline")
    if (digest(task) != CORRECTED_TASK_SHA256 or task.count(NEW_COMMAND.encode()) != 1
            or digest(task.replace(NEW_COMMAND.encode(), OLD_COMMAND.encode())) != ORIGINAL_TASK_SHA256):
        raise ValueError("D2-L task must change only the frozen unittest invocation")
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "d2l-recovery-project.zip"
    with ZipFile(archive, "w", compression=ZIP_STORED) as package:
        for name, data in sorted(project.items()):
            package.writestr(ZipInfo(name), data)
    (output / "task.txt").write_bytes(task)
    manifest = {"project_zip_sha256": digest(archive.read_bytes()), "task_sha256": digest(task),
                "previous_task_sha256": ORIGINAL_TASK_SHA256, "project_sha256": PROJECT_HASHES,
                "expected_readme_sha256": EXPECTED_README_SHA256}
    (output / "fixture-manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())
    return manifest


if __name__ == "__main__":
    print(json.dumps(freeze(Path(sys.argv[1])), indent=2))
