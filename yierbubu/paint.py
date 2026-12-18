from __future__ import annotations

import math
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QPixmap

from .keys import KeyCap, display_box, layout_keys, scene_regions
from .sprites import draw_exit_sprite, draw_switch, exit_kick, exit_raw_frame


THEMES = {
    "一二": {
        "body": "#fffdfb",
        "ear": "#3b271f",
        "inner": "#ffd5e2",
        "blush": "#ffb6c8",
        "nose": "#5a3a32",
        "key": "#ffd7e4",
        "side": "#f0a9c0",
        "down": "#f6c3d4",
        "glow": QColor(255, 120, 168),
        "chair": "#f6b4c8",
        "chair_dark": "#e289a6",
        "bow": True,
    },
    "布布": {
        "body": "#e8b892",
        "ear": "#c48968",
        "inner": "#f6d2b4",
        "blush": "#ffc48a",
        "nose": "#6a4636",
        "key": "#eeeae4",
        "side": "#cfc7bd",
        "down": "#ddd4ca",
        "glow": QColor(255, 255, 255),
        "chair": "#8e8a86",
        "chair_dark": "#6f6b67",
        "bow": False,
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
    theme = THEMES.get(state.character, THEMES["一二"])
    regions = scene_regions(width, height, state.face_pet)
    keys = layout_keys(state.layout)
    switching = state.switch_ms >= 0 and bool(state.switch_to)
    exit_sprite = state.exit_ms >= 160
    show_sticker = sticker is not None and not sticker.isNull() and not switching and state.exit_ms < 0
    show_vector = not exit_sprite and not (switching and state.switch_ms >= 850)
    if show_vector:
        _draw_chair(painter, width, height, theme, state)
        if show_sticker:
            _draw_sticker(painter, regions["character"], sticker, state)
        else:
            _draw_character(painter, width, height, theme, state)
    if exit_sprite:
        draw_exit_sprite(painter, width, height, state.exit_ms, state.character)
    _draw_keyboard(painter, regions["keyboard"], keys, theme, state)
    if show_vector and not show_sticker:
        _draw_arms(painter, width, height, theme, state)
    _draw_mouse(painter, regions["mouse"], theme, state)
    if switching:
        draw_switch(painter, width, height, state.switch_ms, state.character, state.switch_to)
    bubble = QRectF()
    if state.bubble and state.exit_ms < 0:
        bubble = _draw_bubble(painter, width, height, state.bubble)
    raw_exit = exit_raw_frame(state.exit_ms) if state.exit_ms >= 0 else 0
    if raw_exit >= 10:
        _draw_exit_text(painter, width, height, min(1.0, (raw_exit - 10) / 2))
    return bubble


def _draw_chair(painter: QPainter, width: int, height: int, theme: dict, state: SceneState) -> None:
    slide = state.leaving * width * 0.55
    rise = (1 - _ease(state.entrance)) * height * 0.18
    painter.save()
    painter.translate(slide, rise)
    cx, cy = width * 0.50, height * 0.40
    painter.setPen(QPen(INK, 3))
    painter.setBrush(QColor(theme["chair"]))
    painter.drawRoundedRect(QRectF(cx - width * 0.16, cy, width * 0.32, height * 0.16), 18, 18)
    painter.setBrush(QColor(theme["chair_dark"]))
    painter.drawRoundedRect(QRectF(cx - width * 0.18, cy + height * 0.10, width * 0.36, height * 0.08), 12, 12)
    painter.restore()


def _draw_character(painter: QPainter, width: int, height: int, theme: dict, state: SceneState) -> None:
    slide = state.leaving * width * 0.7
    rise = (1 - _ease(state.entrance)) * height * 0.22
    painter.save()
    painter.translate(slide, rise)
    cx = width * 0.50 + state.rub_x * state.rub * 10
    cy = height * 0.30
    painter.translate(cx, cy + 20)
    painter.rotate(state.rub_x * state.rub * 8)
    painter.translate(-cx, -(cy + 20))
    painter.setPen(QPen(INK, 3))
    painter.setBrush(QColor(theme["body"]))
    body = QRectF(cx - 46, cy + 18, 92, 70)
    painter.drawRoundedRect(body, 30, 30)
    _ear(painter, cx - 38, cy - 48, theme, bow=theme["bow"])
    _ear(painter, cx + 22, cy - 50, theme, bow=False)
    head = QRectF(cx - 48, cy - 46, 96, 84)
    painter.setBrush(QColor(theme["body"]))
    painter.drawEllipse(head)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(theme["blush"]))
    painter.drawEllipse(QRectF(cx - 38, cy - 4, 18, 12))
    painter.drawEllipse(QRectF(cx + 20, cy - 4, 18, 12))
    _eyes(painter, cx, cy - 12, state.look)
    painter.setPen(QPen(QColor(theme["nose"]), 2.4))
    painter.setBrush(Qt.NoBrush)
    smile = QPainterPath()
    smile.moveTo(cx - 8, cy + 8)
    smile.quadTo(cx, cy + 16, cx + 8, cy + 8)
    painter.drawPath(smile)
    if state.sweat > 0.05:
        _sweat(painter, cx + 42, cy - 20, state)
    painter.restore()


def _ear(painter: QPainter, x: float, y: float, theme: dict, bow: bool) -> None:
    painter.setPen(QPen(INK, 3))
    painter.setBrush(QColor(theme["ear"]))
    painter.drawEllipse(QRectF(x, y, 28, 26))
    painter.setBrush(QColor(theme["inner"]))
    painter.drawEllipse(QRectF(x + 7, y + 7, 13, 12))
    if bow:
        painter.setBrush(QColor("#f36d92"))
        painter.drawEllipse(QRectF(x + 16, y + 2, 12, 10))
        painter.drawEllipse(QRectF(x + 26, y + 2, 12, 10))


def _eyes(painter: QPainter, cx: float, cy: float, look: float) -> None:
    painter.setPen(Qt.NoPen)
    painter.setBrush(INK)
    shift = max(-4, min(4, look * 5))
    for side in (-16, 16):
        painter.drawEllipse(QRectF(cx + side - 5 + shift, cy, 9, 11))
        painter.setBrush(QColor("white"))
        painter.drawEllipse(QRectF(cx + side - 2 + shift, cy + 1, 3, 3))
        painter.setBrush(INK)


def _sweat(painter: QPainter, x: float, y: float, state: SceneState) -> None:
    painter.setPen(Qt.NoPen)
    drop = QColor(120, 190, 230, int(180 * state.sweat))
    painter.setBrush(drop)
    bob = math.sin(state.clock * 6) * 4
    painter.drawEllipse(QRectF(x, y + bob, 8, 12))
    painter.drawEllipse(QRectF(x + 12, y + 14 - bob, 6, 9))


def _draw_arms(painter: QPainter, width: int, height: int, theme: dict, state: SceneState) -> None:
    slide = state.leaving * width * 0.7
    rise = (1 - _ease(state.entrance)) * height * 0.22
    cx = width * 0.50 + state.rub_x * state.rub * 10 + slide
    cy = height * 0.30 + rise
    keyboard = scene_regions(width, height, state.face_pet)["keyboard"]
    painter.setPen(QPen(INK, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    for hand, side in ((state.hands[0], -1), (state.hands[1], 1)):
        shoulder = QPointF(cx + side * 28, cy + 36)
        hx, hy = hand
        if state.face_pet:
            hx = 1 - hx
        target = QPointF(keyboard[0] + hx * keyboard[2], keyboard[1] + hy * keyboard[3])
        path = QPainterPath(shoulder)
        path.quadTo(QPointF((shoulder.x() + target.x()) / 2, max(shoulder.y(), target.y()) + 16), target)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)
        painter.setBrush(QColor(theme["body"]))
        painter.drawEllipse(target, 12, 11)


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
    text_w = min(metrics.horizontalAdvance(text) + pad * 2, width - 24)
    rect = QRectF((width - text_w) / 2, 8, text_w, 32)
    painter.setPen(QPen(INK, 1.5))
    painter.setBrush(QColor(255, 250, 245, 235))
    painter.drawRoundedRect(rect, 12, 12)
    painter.setPen(INK)
    painter.drawText(rect, Qt.AlignCenter, text)
    return rect


def _draw_exit_text(painter: QPainter, width: int, height: int, leaving: float) -> None:
    painter.setOpacity(min(1.0, leaving * 1.4))
    painter.setPen(QPen(INK, 3))
    painter.setFont(QFont("PingFang SC", 28))
    painter.drawText(QRectF(0, height * 0.34, width, 48), Qt.AlignCenter, "下班")
    painter.setOpacity(1)


def _ease(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)
