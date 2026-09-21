"""Prove a directory is the accepted D1 payload, file for file, byte for byte.

D2 packages the accepted D1 product rather than rebuilding it, so the claim that
matters is equivalence, not "it installs and runs". This compares a tree against
the accepted D1 archive itself -- the archive is the source of truth, and its
own SHA-256 is checked first, so a tampered archive cannot silently redefine
what "accepted" means.

Used twice in D2 acceptance: once on the installer's input tree before building,
and once on the installed tree afterwards. The second run needs
``--allow-extra``, because a real installation legitimately gains
installer-owned files (Inno's uninstaller and its log) and Python writes
``__pycache__`` as soon as the product runs. Those are named explicitly rather
than tolerated silently: anything not named is a failure.

    python packaging/verify_payload_equivalence.py <zip> <sha256> <tree> [--allow-extra GLOB]...
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_stream(handle) -> str:
    digest = hashlib.sha256()
    for chunk in iter(lambda: handle.read(1 << 20), b""):
        digest.update(chunk)
    return digest.hexdigest()


def accepted_manifest(zip_path: Path, expected_sha: str) -> dict[str, str]:
    actual = sha256_file(zip_path)
    print(f"accepted archive : {zip_path}")
    print(f"  expected sha256: {expected_sha}")
    print(f"  actual   sha256: {actual}")
    if actual.lower() != expected_sha.lower():
        raise SystemExit("REFUSING: the accepted D1 archive does not match its recorded hash")
    print("  checksum       : OK")

    manifest: dict[str, str] = {}
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            # Strip the archive's single top-level directory: the tree being
            # compared is that directory's contents, wherever it now lives.
            rel = PurePosixPath(info.filename)
            rel = PurePosixPath(*rel.parts[1:])
            with zf.open(info) as member:
                manifest[str(rel)] = sha256_stream(member)
    return manifest


def tree_manifest(root: Path) -> dict[str, str]:
    manifest: dict[str, str] = {}
    for path in root.rglob("*"):
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            manifest[rel] = sha256_file(path)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("expected_sha")
    parser.add_argument("tree", type=Path)
    parser.add_argument("--allow-extra", action="append", default=[], metavar="GLOB",
                        help="a path pattern that may exist in the tree without being part of "
                             "the accepted payload. Repeatable. Every match is listed.")
    parser.add_argument("--regenerable", action="append", default=[], metavar="GLOB",
                        help="a path pattern that must still be PRESENT but whose bytes may "
                             "differ, because the product regenerates it at run time from a "
                             "file that is itself checked byte-for-byte. Repeatable. Intended "
                             "for __pycache__: CPython rewrites a .pyc whenever its validation "
                             "stamp does not match the .py, and installation changes that "
                             "stamp. Differences outside these patterns always fail.")
    args = parser.parse_args()

    accepted = accepted_manifest(args.zip_path.resolve(), args.expected_sha)
    root = args.tree.resolve()
    print(f"tree under test  : {root}")
    found = tree_manifest(root)

    print(f"  accepted files : {len(accepted)}")
    print(f"  tree files     : {len(found)}")

    missing = sorted(set(accepted) - set(found))
    extra_all = sorted(set(found) - set(accepted))
    shared = set(accepted) & set(found)
    mismatched = sorted(r for r in shared if accepted[r] != found[r])

    allowed_extra = [r for r in extra_all
                     if any(fnmatch(r, pat) for pat in args.allow_extra)]
    unexpected_extra = [r for r in extra_all if r not in set(allowed_extra)]

    regenerable_diff = [r for r in mismatched
                        if any(fnmatch(r, pat) for pat in args.regenerable)]
    real_diff = [r for r in mismatched if r not in set(regenerable_diff)]

    print()
    print(f"  missing from the tree           : {len(missing)}")
    for rel in missing[:40]:
        print(f"    MISSING  {rel}")
    print(f"  differing, regenerable caches   : {len(regenerable_diff)}")
    if regenerable_diff:
        # Summarised, not listed: these are expected. What must be visible is
        # that nothing else hid among them, which the next line proves.
        print(f"    (all matched an explicit --regenerable pattern; "
              f"their sources are verified byte-for-byte above)")
    print(f"  differing, REAL payload files   : {len(real_diff)}")
    for rel in real_diff:          # never truncated: each one would be a defect
        print(f"    DIFFERS  {rel}")
    print(f"  extra, explicitly allowed       : {len(allowed_extra)}")
    for rel in allowed_extra[:40]:
        print(f"    allowed  {rel}")
    print(f"  extra, NOT allowed              : {len(unexpected_extra)}")
    for rel in unexpected_extra[:40]:
        print(f"    UNEXPECTED  {rel}")

    ok = not missing and not real_diff and not unexpected_extra
    print()
    print("PAYLOAD EQUIVALENCE:", "PASS" if ok else "FAIL")
    if ok:
        verified = len(accepted) - len(regenerable_diff)
        print(f"  {verified} of the {len(accepted)} accepted D1 files are present and "
              f"byte-identical")
        if regenerable_diff:
            print(f"  the remaining {len(regenerable_diff)} are regenerable bytecode caches: "
                  f"present, rebuilt by CPython from sources that are themselves identical")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
