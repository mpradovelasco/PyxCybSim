"""Private GUI test storage and read-only Windows settings snapshots."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

NATIVE_ROOT = r"Software\PyxCybSim"


def native_settings_snapshot() -> dict[str, Any]:
    """Read both registry views; never create, delete, restore, or set a value."""
    if sys.platform != "win32":
        return {"applicable": False, "platform": sys.platform}
    import winreg

    def read_tree(path: str, view: int) -> dict[str, Any]:
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_READ | view)
        except FileNotFoundError:
            return {"exists": False}
        with key:
            count, values, stamp = winreg.QueryInfoKey(key)
            entries = []
            for index in range(values):
                name, value, kind = winreg.EnumValue(key, index)
                if isinstance(value, bytes):
                    value = {"hex": value.hex()}
                entries.append([name, kind, value])
            children = {
                name: read_tree(path + "\\" + name, view)
                for name in sorted(winreg.EnumKey(key, index) for index in range(count))
            }
            if winreg.QueryInfoKey(key) != (count, values, stamp):
                raise OSError("Native Qt settings changed while snapshotting " + path)
        return {"exists": True, "last_write": stamp, "values": sorted(entries), "children": children}

    return {
        "applicable": True,
        "root": "HKCU\\" + NATIVE_ROOT,
        "views": {name: read_tree(NATIVE_ROOT, view) for name, view in (
            ("64", winreg.KEY_WOW64_64KEY), ("32", winreg.KEY_WOW64_32KEY),
        )},
    }


def write_snapshot(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def private_layout_factory(path: Path):
    """Provide real QSettings persistence in an explicit, non-fallback INI."""
    target = path.resolve()
    if target.suffix != ".ini":
        raise ValueError("GUI test settings must use an explicit INI file")

    def settings():
        from PySide6.QtCore import QSettings

        if path.resolve() != target:
            raise OSError("GUI test settings path changed after isolation")
        target.parent.mkdir(parents=True, exist_ok=True)
        store = QSettings(str(target), QSettings.Format.IniFormat)
        store.setFallbacksEnabled(False)
        if store.format() != QSettings.Format.IniFormat or Path(store.fileName()).resolve() != target:
            raise OSError("GUI test QSettings escaped its isolated file")
        return store

    return settings


def install_private_layout(path: Path):
    """Replace only the test process provider, without importing Qt eagerly."""
    from gui.pyxcybsim_workbench import main_window

    factory = private_layout_factory(path)
    main_window._layout_settings = factory
    return factory
