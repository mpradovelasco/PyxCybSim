from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CacheRecord:
    provider: str
    model: str
    text: str
    meta: dict[str, Any]


class DiskCache:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def make_key(payload: dict[str, Any]) -> str:
        b = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(b).hexdigest()

    def path_for_key(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def get(self, key: str) -> CacheRecord | None:
        p = self.path_for_key(key)
        if not p.exists():
            return None
        data = json.loads(p.read_text(encoding="utf-8"))
        return CacheRecord(
            provider=data["provider"],
            model=data["model"],
            text=data["text"],
            meta=data.get("meta", {}),
        )

    def set(self, key: str, rec: CacheRecord) -> None:
        p = self.path_for_key(key)
        data = {
            "provider": rec.provider,
            "model": rec.model,
            "text": rec.text,
            "meta": rec.meta,
        }
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def clear(self) -> None:
        """Delete all cached records in this cache directory."""
        if not self.cache_dir.exists():
            return
        for p in self.cache_dir.glob("*.json"):
            try:
                p.unlink()
            except FileNotFoundError:
                pass

    def clear_key(self, key: str) -> None:
        """Delete a single cached record by key (no-op if missing)."""
        p = self.path_for_key(key)
        try:
            p.unlink()
        except FileNotFoundError:
            pass
