from __future__ import annotations

import os
import sys
import time
from datetime import datetime

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QColor, QMovie, QPainter
from PySide6.QtWidgets import QApplication, QMenu, QWidget

from .autostart import AutostartManager
from .director import Director
from .input_hub import InputHub
from .keys import hit_key, layout_keys, scene_regions
from .paint import SceneState, paint_scene
from .settings import Settings, SettingsStore
from .settings_dialog import SettingsDialog
from .sprites import EXIT_MS, SWITCH_MS
from .stickers import Sticker, by_id, with_tag


BASE_W = 680
BASE_H = 460


class PetWindow(QWidget):
    def __init__(
        self,
        settings: Settings,
        store: SettingsStore,
        stickers: tuple[Sticker, ...],
        autostart: AutostartManager | None = None,
        *,
        listen: bool = True,
    ):
        super().__init__()
        self.settings = settings.normalized()
        self.store = store
        self.stickers = stickers
        self.catalog = by_id(stickers)
        self.autostart = autostart or AutostartManager()
        self.director = Director()
        now = time.monotonic()
        self.director.start(now)
        self._born = now
        self._rest_anchor = now
        self._rest_showing = False
        self._rest_shown_at = 0.0
        self._bubble = ""
        self._bubble_until = 0.0
        self._bubble_rect = QRect()
        self._movie: QMovie | None = None
        self._movie_id: str | None = None
        self._pixmap = None
        self._press: QPoint | None = None
        self._press_local = None
        self._origin = QPoint()
        self._dragging = False
        self._leaving = False
        self._exit_started = 0.0
        self._switch_started = 0.0
        self._switch_to = ""
        self._last_global: tuple[int, int] | None = None
        self._warned = False
        self._hovering = False
        self.hub = InputHub()

        self.setWindowTitle("一二布布")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._apply_size()
        self._apply_flags()
        self._apply_opacity()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(33)
        if listen:
            error = self.hub.start()
            if error:
                self._say(error, 6)
                self._warned = True

    def showEvent(self, event):  # noqa: N802
        super().showEvent(event)
        if not self._press:
            self._place_initial()
        QTimer.singleShot(0, self._keep_visible_on_deactivate)

    def toggle_visible(self) -> None:
        self.hide() if self.isVisible() else self.show()

    def set_character(self, name: str) -> None:
        if name not in ("一二", "布布") or name == self.settings.character or self._switch_to or self._leaving:
            return
        self.director.sticker_id = None
        self.director.pinned = False
        self.director.loop_sticker = False
        self._switch_to = name
        self._switch_started = time.monotonic()
        self._bubble = ""

    def play_sticker(self, sticker_id: str) -> None:
        sticker = self.catalog.get(sticker_id)
        if sticker is None:
            return
        self.director.play(sticker.id, time.monotonic(), sticker.play_seconds, pin=True)

    def set_paused(self, paused: bool) -> None:
        self.settings.paused = bool(paused)
        self._save()
        self._say("键鼠响应已暂停。" if paused else "键鼠响应已恢复。")

    def set_click_through(self, enabled: bool) -> None:
        self.settings.click_through = bool(enabled)
        self._save()
        self._apply_flags()
        self._say("鼠标穿透已开启，用托盘可以关。" if enabled else "鼠标穿透已关闭。")

    def set_projection(self, enabled: bool) -> None:
        self.settings.key_projection = bool(enabled)
        self._save()

    def reset_position(self) -> None:
        self.settings.x = None
        self.settings.y = None
        self._place_initial()
        self._save()

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec() != QDialog_Accepted():
            return
        updated = dialog.to_settings()
        previous = self.settings
        self.settings = updated
        if updated.autostart != previous.autostart:
            try:
                self.autostart.set_enabled(updated.autostart)
            except Exception as error:
                self.settings.autostart = previous.autostart
                self._say(f"开机自启动没有改成：{error}", 4)
        self._apply_flags()
        self._apply_size()
        self._apply_opacity()
        self._save()

    def begin_exit(self) -> None:
        if self._leaving:
            return
        self._leaving = True
        self._exit_started = time.monotonic()
        self._switch_to = ""
        self._bubble = ""

    def context_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.addAction("设置…", self.open_settings)
        switch = menu.addMenu("换班")
        for name in ("一二", "布布"):
            action = switch.addAction(name)
            action.setCheckable(True)
            action.setChecked(name == self.settings.character)
            action.triggered.connect(lambda checked=False, name=name: self.set_character(name))
        interact = menu.addMenu("互动")
        grouped: dict[str, list[Sticker]] = {}
        for sticker in self.stickers:
            grouped.setdefault(sticker.group, []).append(sticker)
        for group in ("吃点啥", "喝点啥", "做点啥"):
            sub = interact.addMenu(group)
            for sticker in grouped.get(group, []):
                sub.addAction(sticker.label, lambda checked=False, sid=sticker.id: self.play_sticker(sid))
        home = menu.addMenu("常驻表情")
        pinned = bool((self.settings.home_sticker or "").strip())
        auto = home.addAction("跟随角色自动")
        auto.setCheckable(True)
        auto.setChecked(not pinned)
        auto.triggered.connect(lambda checked=False: self.set_home_sticker(""))
        home.addSeparator()
        current = self.home_sticker_id()
        for sticker in self.stickers:
            action = home.addAction(sticker.label)
            action.setCheckable(True)
            action.setChecked(pinned and sticker.id == current)
            action.triggered.connect(lambda checked=False, sid=sticker.id: self.set_home_sticker(sid))
        menu.addSeparator()
        menu.addAction("隐藏桌宠" if self.isVisible() else "显示桌宠", self.toggle_visible)
        pause = menu.addAction("暂停键鼠响应")
        pause.setCheckable(True)
        pause.setChecked(self.settings.paused)
        pause.triggered.connect(self.set_paused)
        through = menu.addAction("鼠标穿透")
        through.setCheckable(True)
        through.setChecked(self.settings.click_through)
        through.triggered.connect(self.set_click_through)
        projection = menu.addAction("按键投影")
        projection.setCheckable(True)
        projection.setChecked(self.settings.key_projection)
        projection.triggered.connect(self.set_projection)
        menu.addAction("重置位置", self.reset_position)
        menu.addSeparator()
        menu.addAction("退出", self.begin_exit)
        return menu

    def mousePressEvent(self, event):  # noqa: N802
        if self.settings.click_through or self._leaving:
            return
        if event.button() == Qt.RightButton:
            self.context_menu().popup(event.globalPosition().toPoint())
            return
        if event.button() == Qt.LeftButton:
            self._press = event.globalPosition().toPoint()
            self._press_local = event.position()
            self._origin = self.pos()
            self._dragging = False

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._press is None or self.settings.click_through:
            return
        delta = event.globalPosition().toPoint() - self._press
        if delta.manhattanLength() > 8:
            self._dragging = True
            self.move(self._origin + delta)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() != Qt.LeftButton or self._press is None:
            return
        local = self._press_local
        dragged = self._dragging
        self._press = None
        self._dragging = False
        if dragged:
            self.settings.x = self.x()
            self.settings.y = self.y()
            self._save()
            return
        if local is None:
            return
        if self._rest_showing and self._bubble_rect.contains(local.toPoint()):
            self._accept_rest()
            return
        regions = scene_regions(self.width(), self.height(), self.settings.face_pet)
        head = QRect(*regions["head"])
        if head.contains(local.toPoint()):
            center = head.center()
            direction = (local.x() - center.x()) / max(1, head.width()) * 2
            self.director.rub_head(1, direction)
            return
        key_id = hit_key(self._keys(), local.x(), local.y(), regions["keyboard"], self.settings.face_pet)
        if key_id:
            self.director.flash(key_id, time.monotonic())

    def mouseDoubleClickEvent(self, event):  # noqa: N802
        if event.button() != Qt.LeftButton or self._leaving:
            return
        pool = with_tag(self.stickers, "short")
        if pool:
            self.play_sticker(self.director.rng.choice(pool))

    def keyPressEvent(self, event):  # noqa: N802
        if not self.hub.error:
            return
        text = event.text().lower()
        if text:
            self.director.key_down(text, time.monotonic())

    def keyReleaseEvent(self, event):  # noqa: N802
        if not self.hub.error:
            return
        text = event.text().lower()
        if text:
            self.director.key_up(text)

    def paintEvent(self, _event):  # noqa: N802
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 0))
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        pixmap = self._pixmap
        self._bubble_rect = paint_scene(painter, self.width(), self.height(), self._scene(), pixmap).toRect()

    def closeEvent(self, event):  # noqa: N802
        if not self._leaving:
            event.ignore()
            self.begin_exit()
            return
        self.hub.stop()
        event.accept()

    def _on_tick(self) -> None:
        now = time.monotonic()
        self._drain(now)
        if self._leaving:
            self.update()
            if (now - self._exit_started) * 1000 >= EXIT_MS:
                self.hub.stop()
                app = QApplication.instance()
                if app is not None:
                    app.quit()
            return
        if self._switch_to:
            if (now - self._switch_started) * 1000 >= SWITCH_MS:
                self._finish_switch(now)
            else:
                self.update()
                return
        self.director.tick(
            now,
            self._keys(),
            night=_is_night(),
            short_pool=with_tag(self.stickers, "short"),
            long_pool=with_tag(self.stickers, "long"),
            sleep_id=next(iter(with_tag(self.stickers, "sleep")), None),
        )
        self._sync_movie()
        self._update_rest(now)
        if self._bubble and not self._rest_showing and now >= self._bubble_until:
            self._bubble = ""
        self._update_hover()
        self.update()

    def _drain(self, now: float) -> None:
        for item in self.hub.drain():
            kind = item[0]
            if kind == "move":
                x, y = item[1], item[2]
                if self._last_global is not None and not self.settings.paused:
                    self.director.move_pad(x - self._last_global[0], y - self._last_global[1], now)
                self._last_global = (x, y)
            elif self.settings.paused:
                continue
            elif kind == "down":
                self.director.key_down(item[1], now)
            elif kind == "up":
                self.director.key_up(item[1])
            elif kind == "click":
                self.director.click(item[1], item[2], now)
            elif kind == "scroll":
                self.director.scroll(item[1], now)

    def home_sticker_id(self) -> str:
        chosen = (self.settings.home_sticker or "").strip()
        if chosen in self.catalog:
            return chosen
        return "desk" if self.settings.character == "一二" else "notes"

    def set_home_sticker(self, sticker_id: str) -> None:
        self.settings.home_sticker = sticker_id
        self._save()
        self._movie_id = None
        self._sync_movie()
        self.update()

    def _sync_movie(self) -> None:
        sticker_id = self.director.sticker_id or self.home_sticker_id()
        if sticker_id == self._movie_id:
            return
        if self._movie is not None:
            self._movie.stop()
        self._movie = None
        self._movie_id = sticker_id
        self._pixmap = None
        sticker = self.catalog.get(sticker_id or "")
        if sticker is None or not sticker.path.exists():
            return
        movie = QMovie(str(sticker.path))
        if not movie.isValid():
            return
        movie.setCacheMode(QMovie.CacheAll)
        movie.frameChanged.connect(lambda _frame, movie=movie: self._take_frame(movie))
        self._movie = movie
        movie.start()

    def _take_frame(self, movie: QMovie) -> None:
        if movie is self._movie:
            self._pixmap = movie.currentPixmap()
            self.update()

    def _scene(self) -> SceneState:
        now = time.monotonic()
        director = self.director
        return SceneState(
            character=self.settings.character,
            pressed=frozenset(director.pressed),
            flashes=frozenset(director.flashes),
            buttons=frozenset(director.buttons),
            pad=director.pad,
            hands=director.hands,
            look=director.look,
            sweat=director.sweat,
            rub=director.rub,
            rub_x=director.rub_x,
            wheel=director.wheel,
            layout=self.settings.keyboard_layout,
            face_pet=self.settings.face_pet,
            projection=self.settings.key_projection,
            projections=tuple((key_id, now - started) for key_id, started in director.projections.items()),
            bubble=self._bubble,
            entrance=min(1.0, (now - self._born) / 0.9),
            leaving=0,
            clock=now,
            switch_ms=((now - self._switch_started) * 1000) if self._switch_to else -1,
            switch_to=self._switch_to,
            exit_ms=((now - self._exit_started) * 1000) if self._leaving else -1,
        )

    def _finish_switch(self, now: float) -> None:
        name = self._switch_to
        self._switch_to = ""
        self._switch_started = 0
        if name in ("一二", "布布"):
            self.settings.character = name
            self._save()
            self._say(f"换班完成，接下来是{name}。")
        self.director.wake(now)

    def _update_rest(self, now: float) -> None:
        if not self.settings.rest_enabled:
            self._rest_showing = False
            return
        if self._rest_showing:
            if now - self._rest_shown_at > 60:
                self._rest_showing = False
                self._bubble = ""
                self._rest_anchor = now
            return
        if now - self._rest_anchor >= self.settings.rest_minutes * 60:
            self._rest_showing = True
            self._rest_shown_at = now
            self._bubble = "休息时间到，点我歇一会儿"

    def _accept_rest(self) -> None:
        self._rest_showing = False
        self._bubble = ""
        self._rest_anchor = time.monotonic()
        if "rest" in self.catalog:
            self.play_sticker("rest")

    def _update_hover(self) -> None:
        hovering = False
        if self._last_global is not None:
            hovering = self.frameGeometry().contains(QPoint(*self._last_global))
        if hovering != self._hovering:
            self._hovering = hovering
            self._apply_opacity()

    def _say(self, text: str, seconds: float = 2.6) -> None:
        self._bubble = text
        self._bubble_until = time.monotonic() + seconds if text else 0

    def _keys(self):
        return layout_keys(self.settings.keyboard_layout)

    def _apply_size(self) -> None:
        self.resize(int(BASE_W * self.settings.scale), int(BASE_H * self.settings.scale))
        self._clamp()

    def _apply_flags(self) -> None:
        flags = Qt.FramelessWindowHint | Qt.Tool | Qt.NoDropShadowWindowHint | Qt.WindowDoesNotAcceptFocus
        if self.settings.always_on_top:
            flags |= Qt.WindowStaysOnTopHint
        if self.settings.click_through:
            flags |= Qt.WindowTransparentForInput
        visible = self.isVisible()
        position = self.pos()
        self.setWindowFlags(flags)
        self._apply_opacity()
        self.move(position)
        self._clamp()
        if visible:
            self.show()
            self._keep_visible_on_deactivate()

    def _keep_visible_on_deactivate(self) -> None:
        """macOS 给 Qt.Tool 建的是 NSPanel，默认 hidesOnDeactivate=1，
        一切走焦点窗口就被系统隐藏（表现为点别的应用桌宠就消失）。"""
        if sys.platform != "darwin":
            return
        handle = self.windowHandle()
        if handle is None:
            return
        try:
            import objc

            native = objc.objc_object(c_void_p=handle.winId()).window()
            if native is None:
                return
            native.setHidesOnDeactivate_(False)
            if os.environ.get("YIERBUBU_DEBUG"):
                print("native:", native.className(), "hidesOnDeactivate:", native.hidesOnDeactivate())
        except Exception as error:  # pragma: no cover - 仅 macOS 原生兜底
            if os.environ.get("YIERBUBU_DEBUG"):
                print("native patch failed:", error)

    def _apply_opacity(self) -> None:
        opacity = self.settings.opacity
        if self.settings.click_through and self._hovering:
            opacity = min(opacity, 0.5)
        self.setWindowOpacity(opacity)

    def _place_initial(self) -> None:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        if self.settings.x is None or self.settings.y is None:
            self.move(area.right() - self.width() - 48, area.bottom() - self.height() - 48)
        else:
            self.move(self.settings.x, self.settings.y)
        self._clamp()

    def _clamp(self) -> None:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        x = min(max(self.x(), area.left()), max(area.left(), area.right() - self.width()))
        y = min(max(self.y(), area.top()), max(area.top(), area.bottom() - self.height()))
        self.move(x, y)

    def _save(self) -> None:
        self.store.save(self.settings)


def QDialog_Accepted() -> int:
    from PySide6.QtWidgets import QDialog

    return QDialog.Accepted


def _is_night() -> bool:
    hour = datetime.now().hour
    return hour >= 23 or hour < 5
