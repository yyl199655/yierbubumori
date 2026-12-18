from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .paths import asset_path


@dataclass(frozen=True)
class Sticker:
    id: str
    file: str
    label: str
    group: str
    tags: tuple[str, ...]
    duration_ms: int

    @property
    def path(self) -> Path:
        return asset_path("stickers", self.file)

    @property
    def play_seconds(self) -> float:
        return max(2.4, self.duration_ms / 1000)


def load_stickers() -> tuple[Sticker, ...]:
    raw = json.loads(asset_path("stickers.json").read_text(encoding="utf-8"))
    stickers: list[Sticker] = []
    for item in raw.get("stickers", []):
        if not isinstance(item, dict) or not item.get("id") or not item.get("file"):
            continue
        tags = item.get("tags") if isinstance(item.get("tags"), list) else []
        stickers.append(
            Sticker(
                id=str(item["id"]),
                file=str(item["file"]),
                label=str(item.get("label") or item["id"]),
                group=str(item.get("group") or "做点啥"),
                tags=tuple(str(tag) for tag in tags),
                duration_ms=max(1, int(item.get("duration_ms") or 2400)),
            )
        )
    return tuple(stickers)


def by_id(stickers: tuple[Sticker, ...]) -> dict[str, Sticker]:
    return {sticker.id: sticker for sticker in stickers}


def with_tag(stickers: tuple[Sticker, ...], tag: str) -> tuple[str, ...]:
    return tuple(sticker.id for sticker in stickers if tag in sticker.tags)
