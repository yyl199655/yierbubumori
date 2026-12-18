from __future__ import annotations

import queue


class InputHub:
    """Listen for global keyboard and mouse events without consuming them.

    Events are queued so the Qt thread can drain them. The listener threads
    never touch widgets.
    """

    def __init__(self):
        self.events: queue.Queue = queue.Queue()
        self.error = ""
        self._keyboard = None
        self._mouse = None

    def start(self) -> str:
        try:
            from pynput import keyboard, mouse
        except Exception as error:
            self.error = f"没能加载键鼠监听：{error}"
            return self.error
        from .keys import describe_key

        def on_press(key):
            self.events.put(("down", describe_key(key)))

        def on_release(key):
            self.events.put(("up", describe_key(key)))

        def on_move(x, y):
            self.events.put(("move", int(x), int(y)))

        def on_click(x, y, button, pressed):
            name = str(button).replace("Button.", "")
            self.events.put(("click", name, bool(pressed)))

        def on_scroll(x, y, dx, dy):
            self.events.put(("scroll", float(dy)))

        try:
            self._keyboard = keyboard.Listener(on_press=on_press, on_release=on_release)
            self._mouse = mouse.Listener(on_move=on_move, on_click=on_click, on_scroll=on_scroll)
            self._keyboard.start()
            self._mouse.start()
        except Exception as error:
            self.error = f"键鼠监听没有启动：{error}"
            self.stop()
        return self.error

    def drain(self, limit: int = 240) -> list:
        items = []
        last_move = None
        while len(items) < limit:
            try:
                item = self.events.get_nowait()
            except queue.Empty:
                break
            if item[0] == "move":
                last_move = item
            else:
                items.append(item)
        if last_move is not None:
            items.append(last_move)
        return items

    def stop(self) -> None:
        for listener in (self._keyboard, self._mouse):
            if listener is None:
                continue
            try:
                listener.stop()
            except Exception:
                pass
        self._keyboard = None
        self._mouse = None
