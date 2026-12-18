from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from .keys import LAYOUTS
from .paths import settings_path


@dataclass
class Settings:
    character: str = "一二"
    home_sticker: str = ""
    scale: float = 1.0
    opacity: float = 1.0
    always_on_top: bool = True
    key_projection: bool = False
    face_pet: bool = False
    keyboard_layout: str = "87"
    rest_enabled: bool = False
    rest_minutes: int = 30
    autostart: bool = False
    paused: bool = False
    click_through: bool = False
    x: int | None = None
    y: int | None = None

    def normalized(self) -> Settings:
        character = self.character if self.character in ("一二", "布布") else "一二"
        home_sticker = self.home_sticker if isinstance(self.home_sticker, str) else ""
        layout = self.keyboard_layout if self.keyboard_layout in LAYOUTS else "87"
        return Settings(
            character=character,
            home_sticker=home_sticker,
            scale=min(1.5, max(0.5, float(self.scale))),
            opacity=min(1.0, max(0.2, float(self.opacity))),
            always_on_top=bool(self.always_on_top),
            key_projection=bool(self.key_projection),
            face_pet=bool(self.face_pet),
            keyboard_layout=layout,
            rest_enabled=bool(self.rest_enabled),
            rest_minutes=min(180, max(5, int(self.rest_minutes))),
            autostart=bool(self.autostart),
            paused=bool(self.paused),
            click_through=bool(self.click_through),
            x=self.x if isinstance(self.x, int) else None,
            y=self.y if isinstance(self.y, int) else None,
        )


class SettingsStore:
    def __init__(self, path=None):
        self.path = path or settings_path()

    def load(self) -> Settings:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return Settings()
        if not isinstance(data, dict):
            return Settings()
        known = Settings.__dataclass_fields__
        values = {key: data[key] for key in known if key in data}
        try:
            return Settings(**values).normalized()
        except (TypeError, ValueError):
            return Settings()

    def save(self, settings: Settings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(settings.normalized())
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
