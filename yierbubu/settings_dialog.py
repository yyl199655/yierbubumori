from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSlider,
    QSpinBox,
    QVBoxLayout,
)

from .keys import LAYOUTS
from .settings import Settings


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.setWindowTitle("一二布布 · 设置")
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self._settings = settings

        self.character = QComboBox()
        self.character.addItems(["一二", "布布"])
        self.character.setCurrentText(settings.character)

        self.layout_box = QComboBox()
        self.layout_box.addItems(list(LAYOUTS))
        self.layout_box.setCurrentText(settings.keyboard_layout)

        self.scale = QSlider(Qt.Horizontal)
        self.scale.setRange(50, 150)
        self.scale.setValue(int(settings.scale * 100))

        self.opacity = QSlider(Qt.Horizontal)
        self.opacity.setRange(20, 100)
        self.opacity.setValue(int(settings.opacity * 100))

        self.top = QCheckBox("始终置顶")
        self.top.setChecked(settings.always_on_top)
        self.projection = QCheckBox("按键投影")
        self.projection.setChecked(settings.key_projection)
        self.face = QCheckBox("键鼠反向，朝向角色")
        self.face.setChecked(settings.face_pet)
        self.rest = QCheckBox("到时间就提醒休息")
        self.rest.setChecked(settings.rest_enabled)
        self.minutes = QSpinBox()
        self.minutes.setRange(5, 180)
        self.minutes.setSuffix(" 分钟")
        self.minutes.setValue(settings.rest_minutes)
        self.autostart = QCheckBox("开机自启动")
        self.autostart.setChecked(settings.autostart)

        form = QFormLayout()
        form.addRow("角色", self.character)
        form.addRow("键盘布局", self.layout_box)
        form.addRow("大小", self.scale)
        form.addRow("透明度", self.opacity)
        form.addRow("", self.top)
        form.addRow("", self.projection)
        form.addRow("", self.face)
        form.addRow("", self.rest)
        form.addRow("提醒间隔", self.minutes)
        form.addRow("", self.autostart)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def to_settings(self) -> Settings:
        current = self._settings
        return Settings(
            character=self.character.currentText(),
            scale=self.scale.value() / 100,
            opacity=self.opacity.value() / 100,
            always_on_top=self.top.isChecked(),
            key_projection=self.projection.isChecked(),
            face_pet=self.face.isChecked(),
            keyboard_layout=self.layout_box.currentText(),
            rest_enabled=self.rest.isChecked(),
            rest_minutes=self.minutes.value(),
            autostart=self.autostart.isChecked(),
            paused=current.paused,
            click_through=current.click_through,
            x=current.x,
            y=current.y,
        ).normalized()
