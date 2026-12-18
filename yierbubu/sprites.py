from __future__ import annotations

import math
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QImage, QPainter, QPixmap

from .paths import asset_path


SWITCH_MS = 4_720
EXIT_MS = 2_700
EXIT_PREP_MS = 160
PAIR_START = 1_540
PAIR_END = 2_980
JUMP_OFF_START = 850
JUMP_OFF_END = 1_150
FLOOR = 387
_EXIT_STEPS = 21
_EXIT_FRAME_MS = (EXIT_MS - EXIT_PREP_MS) / _EXIT_STEPS


@dataclass(frozen=True)
class SpritePose:
    frame: int
    x: float
    y: float
    scale: float
    alpha: float
    mirror: bool
    pivot_x: float
    pivot_y: float


class Atlas:
    def __init__(self, filename: str, tile_w: int, tile_h: int, columns: int):
        self.path = asset_path("sprites", filename)
        self.tile_w = tile_w
        self.tile_h = tile_h
        self.columns = columns
        self._image: QImage | None = None
        self._tiles: dict[int, QPixmap] = {}

    def tile(self, index: int) -> QPixmap:
        if index in self._tiles:
            return self._tiles[index]
        image = self._load()
        empty = QPixmap()
        if image is None or image.isNull() or index < 0:
            self._tiles[index] = empty
            return empty
        column = index % self.columns
        row = index // self.columns
        x, y = column * self.tile_w, row * self.tile_h
        if x + self.tile_w > image.width() or y + self.tile_h > image.height():
            self._tiles[index] = empty
            return empty
        pixmap = QPixmap.fromImage(image.copy(x, y, self.tile_w, self.tile_h))
        self._tiles[index] = pixmap
        return pixmap

    def _load(self) -> QImage | None:
        if self._image is None:
            self._image = QImage(str(self.path))
        return self._image


_switch_atlas: Atlas | None = None
_exit_atlas: Atlas | None = None


def switch_atlas() -> Atlas:
    global _switch_atlas
    if _switch_atlas is None:
        _switch_atlas = Atlas("character-switch.webp", 240, 240, 8)
    return _switch_atlas


def exit_atlas() -> Atlas:
    global _exit_atlas
    if _exit_atlas is None:
        _exit_atlas = Atlas("exit-frames.webp", 640, 560, 6)
    return _exit_atlas


def switch_poses(time_ms: float, outgoing: str, incoming: str) -> list[SpritePose]:
    """Sprite layers of the 4.7s handoff. Coordinates match the original 600×500 scene."""
    old_x = 423 if outgoing == "一二" else 418
    new_x = 239 if outgoing == "一二" else 258
    meet_in = _between(time_ms, PAIR_START, PAIR_START + 115)
    meet_out = _between(time_ms, PAIR_END, PAIR_END + 110)
    poses: list[SpritePose | None] = []

    if time_ms < PAIR_START + 115:
        if time_ms >= JUMP_OFF_START:
            poses.append(_jump_off(time_ms, outgoing, old_x, 1 - meet_in))
        if time_ms >= 100:
            hop = _hop(time_ms - 100, -75, 139) if time_ms < 820 else _hop(time_ms - 820, 139, new_x)
            lift = (0, 0, 10, 20, 13, 0, 0, 0)[hop[0]]
            poses.append(_standing(incoming, hop[0], hop[1], FLOOR - lift, 1.08, 1 - meet_in))
    if PAIR_START <= time_ms < PAIR_END + 110:
        mirror = outgoing == "一二"
        poses.append(
            SpritePose(
                frame=16 + min(14, int((time_ms - PAIR_START) / 90)),
                x=507 if mirror else 152,
                y=22,
                scale=1.6,
                alpha=meet_in * (1 - meet_out),
                mirror=mirror,
                pivot_x=0,
                pivot_y=0,
            )
        )
    if time_ms >= PAIR_END:
        approach = _between(time_ms, 3_260, 3_800)
        mount = _between(time_ms, 3_800, 4_040)
        x = _mix(_mix(new_x, 343, approach), 381, mount)
        y = _mix(FLOOR, 284, mount) - 12 * math.sin(math.pi * mount)
        walk_time = time_ms - 3_260 if 3_260 <= time_ms < 3_800 else None
        poses.append(_upright(incoming, x, y, _mix(1.08, 1.31, mount), meet_out, walk_time))
        poses.append(_walk_away(time_ms, outgoing, old_x, meet_out))
    return [pose for pose in poses if pose is not None and pose.alpha > 0.02]


def exit_raw_frame(elapsed_ms: float) -> float:
    if elapsed_ms < EXIT_PREP_MS:
        return 0
    return 3 + (min(elapsed_ms, EXIT_MS) - EXIT_PREP_MS) / _EXIT_FRAME_MS


def exit_slot(elapsed_ms: float, character: str) -> int | None:
    if elapsed_ms < EXIT_PREP_MS:
        return None
    local = max(0, min(19, int(exit_raw_frame(elapsed_ms)) - 3))
    return local + (20 if character == "布布" else 0)


def exit_kick(elapsed_ms: float) -> float:
    """0 before the kick, then 0–1 as the desk is shoved away."""
    raw = exit_raw_frame(elapsed_ms) if elapsed_ms >= 0 else 0
    if raw < 9:
        return 0
    return _ease_out(min(1.0, (raw - 9) / 4.2))


def draw_switch(painter: QPainter, width: int, height: int, elapsed_ms: float, outgoing: str, incoming: str) -> None:
    wide = _between(elapsed_ms, 640, 850) * (1 - _between(elapsed_ms, 3_640, 4_040))
    scale = 1 - 0.16 * wide

    def paint() -> None:
        painter.save()
        painter.translate(310, 397)
        painter.scale(scale, scale)
        painter.translate(-360, -387)
        _paint_poses(painter, switch_atlas(), switch_poses(elapsed_ms, outgoing, incoming))
        painter.restore()

    _draw_on_scene(painter, width, height, paint)


def draw_exit_sprite(painter: QPainter, width: int, height: int, elapsed_ms: float, character: str) -> None:
    slot = exit_slot(elapsed_ms, character)
    if slot is None:
        return
    tile = exit_atlas().tile(slot)
    if tile.isNull():
        return
    slide = 10 * _smooth((exit_raw_frame(elapsed_ms) - 14) / 3)

    def paint() -> None:
        painter.drawPixmap(QRectF(96 + slide, 2, 240 * 2.06, 210 * 2.06), tile, QRectF(0, 0, tile.width(), tile.height()))

    _draw_on_scene(painter, width, height, paint)


def _draw_on_scene(painter: QPainter, width: int, height: int, paint) -> None:
    fit = min(width / 600, height / 500)
    painter.save()
    painter.translate((width - 600 * fit) / 2, (height - 500 * fit) / 2)
    painter.scale(fit, fit)
    paint()
    painter.restore()


def _paint_poses(painter: QPainter, atlas: Atlas, poses: list[SpritePose]) -> None:
    for pose in poses:
        tile = atlas.tile(pose.frame)
        if tile.isNull():
            continue
        painter.save()
        painter.setOpacity(pose.alpha)
        painter.translate(pose.x, pose.y)
        painter.scale(-pose.scale if pose.mirror else pose.scale, pose.scale)
        painter.drawPixmap(QPointF(-pose.pivot_x, -pose.pivot_y), tile)
        painter.restore()


def _standing(character: str, frame: int, x: float, y: float, scale: float, alpha: float) -> SpritePose:
    base = 0 if character == "一二" else 8
    return SpritePose(base + frame, x, y, scale, alpha, False, 101, 228)


def _jump_off(time_ms: float, character: str, landing_x: float, alpha: float) -> SpritePose:
    progress = _clamp((time_ms - JUMP_OFF_START) / (JUMP_OFF_END - JUMP_OFF_START))
    x = _mix(503, landing_x, 1 - (1 - progress) ** 2)
    y = _mix(284, FLOOR, progress ** 2) - 28 * math.sin(math.pi * progress)
    scale = _mix(1.36, 1.08, progress)
    frame = 1 if 0.12 < progress < 0.87 else 0
    bubu = character == "布布"
    index = 45 + frame * 4 if bubu else 31 + frame
    return SpritePose(index, x, y, scale, alpha, not bubu, 121, 222 if bubu else (210 if frame else 211))


def _upright(character: str, x: float, y: float, scale: float, alpha: float, walk_time: float | None) -> SpritePose:
    bubu = character == "布布"
    stride = int((walk_time or 0) / 40)
    if bubu:
        frame = 45 + stride
    elif walk_time is None:
        frame = 31
    else:
        frame = 71 + stride % 12
    return SpritePose(frame, x, y, scale, alpha, bubu, 121, 222 if bubu else 211)


def _walk_away(time_ms: float, outgoing: str, start_x: float, alpha: float) -> SpritePose | None:
    walk = _clamp((time_ms - PAIR_END) / 1_050)
    if walk >= 1:
        return None
    x = _mix(start_x, -137, 0.2 * walk + 0.8 * walk ** 1.36)
    y = _mix(FLOOR, 460, _between(time_ms, PAIR_END, PAIR_END + 640))
    stride = min(11, int((time_ms - PAIR_END) / 90))
    base = 33 if outgoing == "一二" else 59
    return SpritePose(base + stride, x, y, 1.09 if outgoing == "一二" else 1.07, alpha, False, 116, 205)


def _hop(elapsed: float, x0: float, x1: float) -> tuple[int, float]:
    tick = min(elapsed / 90, 7.999)
    index = int(tick)
    travel = (0, 0.18, 0.37, 0.62, 0.87, 1, 1, 1, 1)
    frac = tick - index
    progress = travel[index] + (travel[index + 1] - travel[index]) * frac
    return index, _mix(x0, x1, progress)


def _between(time_ms: float, start: float, end: float) -> float:
    if end == start:
        return 0
    return _smooth((time_ms - start) / (end - start))


def _mix(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _clamp(value: float, low: float = 0, high: float = 1) -> float:
    return max(low, min(high, value))


def _smooth(value: float) -> float:
    value = _clamp(value)
    return value * value * (3 - 2 * value)


def _ease_out(value: float) -> float:
    value = _clamp(value)
    return 1 - (1 - value) ** 3
