from __future__ import annotations

import json
import asyncio
from dataclasses import dataclass, field, fields, asdict
from typing import get_origin, get_args, Optional
from pathlib import Path
from typing import Any, Dict

from app.config import config


@dataclass
class GameSettings:
    # ---- Your settings ----
    base_tax: float = 0.20  # percentage as a float, e.g., 0.2 for 20%
    max_dirty_units: int = 500
    fuel_tank_capacity: int = 120
    fuel_consumption_rate: int = 1  # units per distance
    company_name_change_cost: int = 10000
    vehicle_name_change_cost: int = 5000

    # region Code to make settings load/save easier

    # ---- Internal fields (not part of persisted settings) ----
    _loaded: bool = field(default=False, init=False, repr=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False, repr=False)

    @classmethod
    def _public_fields(cls):
        return [f for f in fields(cls) if not f.name.startswith("_")]

    @classmethod
    def _public_field_names(cls) -> list[str]:
        return [f.name for f in cls._public_fields()]

    # ------------------------------------------------------------------
    # Type casting (kills int/float IDE warnings)
    # ------------------------------------------------------------------

    @classmethod
    def _cast_value(cls, target_type: type, value: Any) -> Any:
        if value is None:
            return None

        origin = get_origin(target_type)
        if origin is Optional:
            (inner,) = get_args(target_type)
            return cls._cast_value(inner, value)

        try:
            if target_type is int:
                return int(value)
            if target_type is float:
                return float(value)
            if target_type is bool:
                if isinstance(value, str):
                    return value.strip().lower() in {"1", "true", "yes", "y", "on"}
                return bool(value)
            if target_type is str:
                return str(value)
        except (TypeError, ValueError):
            return value

        return value

    # ------------------------------------------------------------------
    # Serialization / deserialization
    # ------------------------------------------------------------------

    @classmethod
    def defaults_dict(cls) -> Dict[str, Any]:
        obj = cls()
        return {f.name: getattr(obj, f.name) for f in cls._public_fields()}

    @classmethod
    def from_dict_merge_defaults(cls, data: Dict[str, Any] | None) -> "GameSettings":
        defaults = cls.defaults_dict()
        incoming = data or {}

        casted: Dict[str, Any] = {}
        for f in cls._public_fields():
            if f.name in incoming:
                casted[f.name] = cls._cast_value(f.type, incoming[f.name])

        merged = {**defaults, **casted}
        return cls(**merged)

    def to_json_dict(self) -> Dict[str, Any]:
        return {name: getattr(self, name) for name in self._public_field_names()}

    def _copy_from(self, other: "GameSettings") -> None:
        for name in self._public_field_names():
            setattr(self, name, getattr(other, name))

    # ------------------------------------------------------------------
    # Loading logic
    # ------------------------------------------------------------------

    async def load(
            self,
            *,
            json_path: str | Path = "settings.json",
            force_reload: bool = False,
            write_cache_on_db_fetch: bool = True,
    ) -> "GameSettings":

        if self._loaded and not force_reload:
            return self

        async with self._lock:
            if self._loaded and not force_reload:
                return self

            json_path = Path(json_path)

            # 1) Disk cache
            if json_path.exists():
                data = self._read_json_file(json_path)
                loaded = self.from_dict_merge_defaults(data)
                self._copy_from(loaded)
                self._loaded = True
                return self

            # 2) DB fallback
            doc = await config.current_db_schema.settings.find_one(
                {"setting_name": "game_settings"},
                projection={"_id": 0, "setting_name": 0},
            )

            if not doc:
                self._loaded = True
                self._write_json_file(json_path)
                return self

            loaded = self.from_dict_merge_defaults(doc)
            self._copy_from(loaded)
            self._loaded = True

            if write_cache_on_db_fetch:
                self._write_json_file(json_path)

            return self

    async def save(self):
        async with self._lock:
            doc = self.to_json_dict()
            doc["setting_name"] = "game_settings"

            await config.current_db_schema.settings.update_one(
                {"setting_name": "game_settings"},
                {"$set": doc},
                upsert=True,
            )

            json_path = Path("settings.json")
            self._write_json_file(json_path)
    # ------------------------------------------------------------------
    # Cache invalidation
    # ------------------------------------------------------------------

    @staticmethod
    def invalidate_disk_cache(*, json_path: str | Path = "settings.json") -> bool:
        path = Path(json_path)
        if path.exists():
            path.unlink()
            return True
        return False

    def invalidate_memory_cache(self) -> None:
        self._loaded = False

    # ------------------------------------------------------------------
    # File IO
    # ------------------------------------------------------------------

    @staticmethod
    def _read_json_file(path: Path) -> Dict[str, Any]:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _write_json_file(self, path: Path) -> None:
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(self.to_json_dict(), f, ensure_ascii=False, indent=2)
        tmp.replace(path)
    #endregion.gitignore