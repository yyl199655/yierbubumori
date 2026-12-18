from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon


class TrayController:
    def __init__(self, pet):
        self.pet = pet
        self.tray = QSystemTrayIcon(_icon(), pet)
        self.tray.setToolTip("一二布布")
        menu = QMenu()
        menu.aboutToShow.connect(lambda: self._fill(menu))
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._activated)
        self._fill(menu)

    def show(self) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def hide(self) -> None:
        self.tray.hide()

    def _fill(self, menu: QMenu) -> None:
        menu.clear()
        pet = self.pet
        menu.addAction("设置…", pet.open_settings)
        menu.addAction("隐藏桌宠" if pet.isVisible() else "显示桌宠", pet.toggle_visible)
        for name in ("一二", "布布"):
            action = QAction(name, menu)
            action.setCheckable(True)
            action.setChecked(pet.settings.character == name)
            action.triggered.connect(lambda checked=False, name=name: pet.set_character(name))
            menu.addAction(action)
        pause = QAction("暂停键鼠响应", menu)
        pause.setCheckable(True)
        pause.setChecked(pet.settings.paused)
        pause.triggered.connect(pet.set_paused)
        menu.addAction(pause)
        through = QAction("鼠标穿透", menu)
        through.setCheckable(True)
        through.setChecked(pet.settings.click_through)
        through.triggered.connect(pet.set_click_through)
        menu.addAction(through)
        menu.addAction("重置位置", pet.reset_position)
        menu.addSeparator()
        menu.addAction("退出", pet.begin_exit)

    def _activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.pet.toggle_visible()


def _icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor("#3b271f"))
    painter.setBrush(QColor("#fffdfb"))
    painter.drawEllipse(8, 10, 48, 44)
    painter.setBrush(QColor("#3b271f"))
    painter.drawEllipse(12, 6, 16, 16)
    painter.drawEllipse(36, 6, 16, 16)
    painter.setBrush(QColor("#ffb6c8"))
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(16, 30, 10, 7)
    painter.drawEllipse(38, 30, 10, 7)
    painter.setBrush(QColor("#3b271f"))
    painter.drawEllipse(24, 28, 5, 6)
    painter.drawEllipse(35, 28, 5, 6)
    painter.end()
    return QIcon(pixmap)
