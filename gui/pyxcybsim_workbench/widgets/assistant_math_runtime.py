"""Stage only the trusted files needed by the Windows math worker."""
from __future__ import annotations

import _winapi
import io
import msvcrt
import os
import shutil
import stat
import sys
import zipfile
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

from .assistant_math import BUNDLE_NAME, MINI_RACER_VERSION

_APP_FILES = (
    "__init__.py", "pyxcybsim_workbench/__init__.py", "pyxcybsim_workbench/modes.py",
    "pyxcybsim_workbench/settings.py", "pyxcybsim_workbench/widgets/__init__.py",
    "pyxcybsim_workbench/widgets/assistant_math.py", "pyxcybsim_workbench/widgets/assistant_math_svg.py",
    "pyxcybsim_workbench/widgets/assistant_rendering.py",
    f"pyxcybsim_workbench/resources/mathjax/{BUNDLE_NAME}",
)
_PYTHON_EXTENSIONS = (
    "_asyncio", "_bz2", "_ctypes", "_decimal", "_elementtree", "_hashlib",
    "_lzma", "_overlapped", "_queue", "_socket", "_ssl", "pyexpat", "select", "unicodedata",
)
_CRT = ("vcruntime140.dll", "vcruntime140_1.dll")
_QT_CRT = ("msvcp140.dll", "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140_codecvt_ids.dll", *_CRT)
_CONDA_LIBRARIES = (
    "zlib.dll", "libbz2.dll", "ffi-8.dll", "libcrypto-3-x64.dll", "libssl-3-x64.dll",
    "liblzma.dll", "libexpat.dll", "double-conversion.dll", "pcre2-16.dll", "zstd.dll",
    "libpng16.dll", "freetype.dll",
)
_REPARSE = stat.FILE_ATTRIBUTE_REPARSE_POINT
_STDLIB_LOCK = Lock()
_STDLIB_IMAGE = None


def _file_type(path):
    info = path.lstat()
    if info.st_file_attributes & _REPARSE:
        raise OSError("renderer runtime cannot follow a reparse point")
    return info.st_mode


@contextmanager
def _open_source(source):
    expected = source.lstat()
    if expected.st_file_attributes & _REPARSE or not stat.S_ISREG(expected.st_mode):
        raise OSError("renderer runtime input must be a plain file")
    # Hold one read-only handle without write/delete sharing. Conda can use
    # ordinary hardlinks in its own source directory; no ACL is changed there.
    handle = _winapi.CreateFile(str(source), 0x80000000, 1, 0, 3, 0x00200000, 0)
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_BINARY | os.O_RDONLY)
    except OSError:
        _winapi.CloseHandle(handle)
        raise
    with os.fdopen(fd, "rb") as reader:
        info = os.fstat(reader.fileno())
        if (info.st_file_attributes & _REPARSE or not stat.S_ISREG(info.st_mode)
                or (info.st_dev, info.st_ino) != (expected.st_dev, expected.st_ino)):
            raise OSError("renderer runtime input changed while opening")
        yield reader


def _copy(source, target, check):
    check()
    with _open_source(source) as reader:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            shutil.copyfileobj(reader, output, length=1024 * 1024)


def _copy_files(parent, target, names, check):
    if not stat.S_ISDIR(_file_type(parent)):
        raise OSError("renderer runtime source is not a plain directory")
    for name in names:
        _copy(parent / name, target / name, check)


def _copy_matches(parent, target, patterns, check):
    if not stat.S_ISDIR(_file_type(parent)):
        raise OSError("renderer runtime source is not a plain directory")
    for pattern in patterns:
        for source in sorted(parent.glob(pattern)):
            _copy(source, target / source.name, check)


def _module_extension(source, name):
    plain = source / f"{name}.pyd"
    if plain.is_file():
        return plain.name
    matches = sorted(source.glob(f"{name}.cp*-win_amd64.pyd"))
    if len(matches) != 1:
        raise OSError(f"renderer binding is missing or ambiguous: {name}")
    return matches[0].name


def _build_stdlib_archive(library, check):
    """Development-only image from the active interpreter's standard library."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for parent, directories, files in os.walk(library):
            check()
            parent = Path(parent)
            directories[:] = [name for name in directories
                              if name not in {"site-packages", "__pycache__", "test", "tests", "idlelib",
                                              "tkinter", "turtledemo", "ensurepip"}
                              and stat.S_ISDIR(_file_type(parent / name))]
            for name in files:
                if name.endswith(".py"):
                    source = parent / name
                    check()
                    with _open_source(source) as reader:
                        archive.writestr(source.relative_to(library).as_posix(), reader.read())
    return buffer.getvalue()


def _stdlib_archive(library, check):
    global _STDLIB_IMAGE
    while not _STDLIB_LOCK.acquire(timeout=.05):
        check()
    try:
        check()
        if _STDLIB_IMAGE is None:
            _STDLIB_IMAGE = _build_stdlib_archive(library, check)
        return _STDLIB_IMAGE
    finally:
        _STDLIB_LOCK.release()


def _stage_python(source, target, version, embedded, check):
    _copy_files(source, target, ("python.exe", "python3.dll", f"python{version}.dll", *_CRT), check)
    archive = f"python{version}.zip"
    if embedded:
        _copy_files(source, target, (archive,), check)
        _copy_files(source, target, (f"{name}.pyd" for name in _PYTHON_EXTENSIONS), check)
        _copy_matches(source, target, ("libffi*.dll", "libcrypto*.dll", "libssl*.dll"), check)
    else:
        if not stat.S_ISDIR(_file_type(source / "Lib")):
            raise OSError("renderer development standard library is missing")
        archive_bytes = _stdlib_archive(source / "Lib", check)
        check()
        with (target / archive).open("xb") as output:
            output.write(archive_bytes)
        _copy_files(source / "DLLs", target, (f"{name}.pyd" for name in _PYTHON_EXTENSIONS), check)
    # Private paths avoid sitecustomize and .pth hooks in the main product.
    with (target / f"python{version}._pth").open("x", encoding="ascii") as paths:
        paths.write(f"{archive}\n.\n..\\app\n")


def _stage_qt(packages, native, layout, check):
    pyside = packages / "PySide6"
    shiboken = packages / "shiboken6"
    target = layout / "app"
    _copy_files(pyside, target / "PySide6",
                ("__init__.py", *(_module_extension(pyside, name) for name in ("QtCore", "QtGui", "QtSvg"))), check)
    _copy_files(shiboken, target / "shiboken6", ("__init__.py", _module_extension(shiboken, "Shiboken")), check)
    _copy_matches(pyside, target / "PySide6", ("_config.py", "_git_pyside_version.py"), check)
    _copy_matches(shiboken, target / "shiboken6", ("_config.py", "_git_shiboken_module_version.py"), check)
    qt_dlls = ("Qt6Core.dll", "Qt6Gui.dll", "Qt6Svg.dll")
    if (pyside / "Qt6Core.dll").is_file():
        _copy_files(pyside, target / "PySide6", (*qt_dlls, "pyside6.abi3.dll"), check)
        _copy_files(shiboken, target / "shiboken6", ("shiboken6.abi3.dll",), check)
        _copy_matches(pyside, target / "PySide6", _QT_CRT, check)
        _copy_matches(shiboken, target / "shiboken6", _QT_CRT, check)
    else:
        version = sys.winver.replace(".", "")
        _copy_files(native, layout / "python", (*qt_dlls, f"pyside6.cp{version}-win_amd64.dll",
                                                f"shiboken6.cp{version}-win_amd64.dll",
                                                *_CONDA_LIBRARIES, *_QT_CRT[:4]), check)
        _copy_matches(native, layout / "python", ("icudt[0-9][0-9].dll", "icuin[0-9][0-9].dll",
                                                 "icuuc[0-9][0-9].dll"), check)


def stage_runtime(root, check):
    """Prepare an isolated Python tree beneath a newly protected NTFS directory."""
    version = sys.winver.replace(".", "")
    interpreter = Path(sys.executable).parent
    embedded = (interpreter / f"python{version}.zip").is_file()
    packages = interpreter.parent / "app" if embedded else interpreter / "Lib" / "site-packages"
    target = root / "python"
    _stage_python(interpreter, target, version, embedded, check)
    _stage_qt(packages, interpreter / "Library" / "bin", root, check)
    _copy_files(Path(__file__).resolve().parents[2], root / "app" / "gui", _APP_FILES, check)
    mini = packages / "py_mini_racer"
    _copy_files(mini, root / "app" / "py_mini_racer", ("mini_racer.dll", "icudtl.dat"), check)
    _copy_matches(mini, root / "app" / "py_mini_racer", ("*.py",), check)
    metadata = f"mini_racer-{MINI_RACER_VERSION}.dist-info"
    _copy_files(packages / metadata, root / "app" / metadata, ("METADATA",), check)
    return target / "python.exe"
