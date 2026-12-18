from __future__ import annotations

import sys

from PySide6.QtCore import QSharedMemory
from PySide6.QtWidgets import QApplication

from .autostart import AutostartManager
from .pet_window import PetWindow
from .settings import SettingsStore
from .stickers import load_stickers
from .tray import TrayController


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("一二布布")
    app.setQuitOnLastWindowClosed(False)
    lock = _single_instance()
    if lock is None:
        print("一二布布已经在运行。")
        return 0
    app._instance_lock = lock  # keep the shared memory alive for this process

    store = SettingsStore()
    settings = store.load()
    pet = PetWindow(settings, store, load_stickers(), AutostartManager())
    tray = TrayController(pet)
    tray.show()
    pet.show()
    code = app.exec()
    tray.hide()
    pet.hub.stop()
    return code


def _single_instance() -> QSharedMemory | None:
    memory = QSharedMemory("yierbubumori-pet-v1")
    if memory.create(1):
        return memory
    if memory.attach():
        memory.detach()
    if memory.create(1):
        return memory
    return None


if __name__ == "__main__":
    raise SystemExit(main())
