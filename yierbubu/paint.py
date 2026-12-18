from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap

from .keys import KeyCap, display_box, layout_keys, scene_regions
from .sprites import draw_exit_sprite, draw_switch, exit_kick, exit_raw_frame


THEMES = {
    "一二": {
        "body": "#fffdfb",
        "ear": "#4a3327",
        "inner": "#ffd5e2",
        "blush": "#ffb3c4",
        "belly": "#4a3327",
        "nose": "#5a3a32",
        "key": "#ffd7e4",
        "side": "#f0a9c0",
        "down": "#f6c3d4",
        "glow": QColor(255, 120, 168),
        "chair": "#f6b4c8",
        "chair_dark": "#e289a6",
    },
    "布布": {
        "body": "#dcab84",
        "ear": "#c9976f",
        "inner": "#b9865d",
        "blush": "#f3d6a4",
        "belly": "#f3d6a4",
        "nose": "#6a4636",
        "key": "#eeeae4",
        "side": "#cfc7bd",
        "down": "#ddd4ca",
        "glow": QColor(255, 255, 255),
        "chair": "#8e8a86",
        "chair_dark": "#6f6b67",
    },
}
INK = QColor("#4a2c24")


@dataclass
class SceneState:
    character: str
    pressed: frozenset[str]
    flashes: frozenset[str]
    buttons: frozenset[str]
    pad: tuple[float, float]
    hands: tuple[tuple[float, float], tuple[float, float]]
    look: float
    sweat: float
    rub: float
    rub_x: float
    wheel: float
    layout: str
    face_pet: bool
    projection: bool
    projections: tuple[tuple[str, float], ...]
    bubble: str
    entrance: float
    leaving: float
    clock: float
    switch_ms: float = -1
    switch_to: str = ""
    exit_ms: float = -1


def paint_scene(painter: QPainter, width: int, height: int, state: SceneState, sticker: QPixmap | None) -> QRectF:
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    theme = THEMES.get(state.character, THEMES["一二"])
    regions = scene_regions(width, height, state.face_pet)
    keys = layout_keys(state.layout)
    switching = state.switch_ms >= 0 and bool(state.switch_to)
    exit_sprite = state.exit_ms >= 160
    show_sticker = sticker is not None and not sticker.isNull() and not switching and state.exit_ms < 0
    if show_sticker:
        _draw_sticker(painter, regions["character"], sticker, state)
    if exit_sprite:
        draw_exit_sprite(painter, width, height, state.exit_ms, state.character)
    keyboard = regions["keyboard"]
    if keyboard[2] > 0 and keyboard[3] > 0:
        _draw_keyboard(painter, keyboard, keys, theme, state)
    mouse = regions["mouse"]
    if mouse[2] > 0 and mouse[3] > 0:
        _draw_mouse(painter, mouse, theme, state)
    if switching:
        draw_switch(painter, width, height, state.switch_ms, state.character, state.switch_to)
    bubble = QRectF()
    if state.bubble and state.exit_ms < 0:
        bubble = _draw_bubble(painter, width, height, state.bubble)
    raw_exit = exit_raw_frame(state.exit_ms) if state.exit_ms >= 0 else 0
    if raw_exit >= 10:
        _draw_exit_text(painter, width, height, min(1.0, (raw_exit - 10) / 2))
    return bubble


def _draw_sticker(painter: QPainter, area: tuple[int, int, int, int], pixmap: QPixmap, state: SceneState) -> None:
    ax, ay, aw, ah = area
    slide = state.leaving * aw
    rise = (1 - _ease(state.entrance)) * ah * 0.3
    scale = min(aw / pixmap.width(), ah / pixmap.height())
    tw, th = pixmap.width() * scale, pixmap.height() * scale
    target = QRectF(ax + (aw - tw) / 2 + slide, ay + ah - th + rise, tw, th)
    painter.setOpacity(max(0.0, 1 - state.leaving))
    painter.drawPixmap(target.toRect(), pixmap)
    painter.setOpacity(1)


def _draw_keyboard(painter: QPainter, area: tuple[int, int, int, int], keys: list[KeyCap], theme: dict, state: SceneState) -> None:
    ax, ay, aw, ah = area
    kick = exit_kick(state.exit_ms)
    direction = -1 if not state.face_pet else 1
    painter.save()
    painter.translate(ax + aw / 2, ay + ah / 2)
    painter.rotate(direction * -7 * kick)
    painter.translate(-(ax + aw / 2) + direction * -50 * kick, -(ay + ah / 2) + 22 * kick)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(255, 244, 232, 214))
    painter.drawRoundedRect(QRectF(ax - 8, ay - 8, aw + 16, ah + 16), 16, 16)
    by_id = {key.id: key for key in keys}
    for key in keys:
        down = key.id in state.pressed or key.id in state.flashes
        _keycap(painter, ax, ay, aw, ah, key, theme, state.face_pet, down, 0)
    if state.projection:
        for key_id, age in state.projections:
            key = by_id.get(key_id)
            if key is None:
                continue
            _projected(painter, ax, ay, aw, ah, key, theme, state.face_pet, age)
    painter.restore()


def _keycap(painter, ax, ay, aw, ah, key: KeyCap, theme, face_pet, down, lift) -> None:
    x, y, w, h = display_box(key, face_pet)
    rect = QRectF(ax + x * aw, ay + y * ah - lift + (3 if down else 0), w * aw, h * ah - 2)
    painter.setPen(QPen(INK, 1.4))
    painter.setBrush(QColor(theme["down"] if down else theme["key"]))
    painter.drawRoundedRect(rect, 5, 5)
    if key.label and rect.width() > 16:
        painter.setPen(INK)
        painter.setFont(QFont("Arial", max(6, int(rect.height() * 0.38))))
        painter.drawText(rect, Qt.AlignCenter, key.label)


def _projected(painter, ax, ay, aw, ah, key: KeyCap, theme, face_pet, age: float) -> None:
    life = max(0.0, 1 - age / 0.42)
    if life <= 0:
        return
    x, y, w, h = display_box(key, face_pet)
    grow = 1 + (1 - life) * 0.7
    rect_w, rect_h = w * aw * grow, h * ah * grow
    cx = ax + (x + w / 2) * aw
    cy = ay + (y + h / 2) * ah - (1 - life) * 36
    rect = QRectF(cx - rect_w / 2, cy - rect_h / 2, rect_w, rect_h)
    glow = QColor(theme["glow"])
    glow.setAlpha(int(90 * life))
    painter.setPen(Qt.NoPen)
    painter.setBrush(glow)
    painter.drawRoundedRect(rect.adjusted(-4, -8, 4, 4), 8, 8)
    painter.setOpacity(life)
    painter.setPen(QPen(INK, 1.4))
    painter.setBrush(QColor(theme["key"]))
    painter.drawRoundedRect(rect, 6, 6)
    painter.setOpacity(1)


def _draw_mouse(painter: QPainter, area: tuple[int, int, int, int], theme: dict, state: SceneState) -> None:
    kick = exit_kick(state.exit_ms)
    direction = -1 if not state.face_pet else 1
    painter.save()
    painter.translate(direction * -18 * kick, 10 * kick)
    _draw_mouse_body(painter, area, theme, state)
    painter.restore()


def _draw_mouse_body(painter: QPainter, area: tuple[int, int, int, int], theme: dict, state: SceneState) -> None:
    ax, ay, aw, ah = area
    painter.setPen(QPen(INK, 2.4))
    painter.setBrush(QColor("#fffdf8"))
    body = QRectF(ax + aw * 0.22, ay + ah * 0.08, aw * 0.56, ah * 0.78)
    painter.drawRoundedRect(body, body.width() / 2, body.width() / 2)
    mid = body.center().x()
    painter.drawLine(QPointF(mid, body.top() + 8), QPointF(mid, body.top() + body.height() * 0.42))
    left = QRectF(body.left() + 4, body.top() + 6, body.width() / 2 - 6, body.height() * 0.34)
    right = QRectF(mid + 2, body.top() + 6, body.width() / 2 - 6, body.height() * 0.34)
    wheel = QRectF(mid - 5, body.top() + body.height() * 0.16 + state.wheel * 2, 10, 16)
    painter.setBrush(QColor(theme["down"] if "left" in state.buttons else theme["key"]))
    painter.drawRoundedRect(left, 8, 8)
    painter.setBrush(QColor(theme["down"] if "right" in state.buttons else theme["key"]))
    painter.drawRoundedRect(right, 8, 8)
    painter.setBrush(QColor(theme["down"] if "middle" in state.buttons else "#d9d2ca"))
    painter.drawRoundedRect(wheel, 4, 4)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor("#ff8a3d"))
    px = ax + 8 + state.pad[0] * (aw - 18)
    py = ay + ah * 0.72 + state.pad[1] * (ah * 0.18)
    painter.drawEllipse(QRectF(px, py, 10, 10))


def _draw_bubble(painter: QPainter, width: int, height: int, text: str) -> QRectF:
    painter.setFont(QFont("PingFang SC", 11))
    metrics = painter.fontMetrics()
    pad = 12
    limit = max(60, width - 24 - pad * 2)
    body = metrics.elidedText(text, Qt.ElideRight, int(limit))
    text_w = min(metrics.horizontalAdvance(text) + pad * 2, width - 24)
    rect = QRectF((width - text_w) / 2, 8, text_w, 32)
    painter.setPen(QPen(INK, 1.5))
    painter.setBrush(QColor(255, 250, 245, 235))
    painter.drawRoundedRect(rect, 12, 12)
    painter.setPen(INK)
    painter.drawText(rect, Qt.AlignCenter, body)
    return rect


def _draw_exit_text(painter: QPainter, width: int, height: int, leaving: float) -> None:
    painter.setOpacity(min(1.0, leaving * 1.4))
    painter.setPen(QPen(INK, 3))
    size = max(16, int(width * 0.10))
    painter.setFont(QFont("PingFang SC", size))
    painter.drawText(QRectF(0, height * 0.01, width, size * 1.6), Qt.AlignCenter, "下班")
    painter.setOpacity(1)


def _ease(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)
