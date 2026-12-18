from __future__ import annotations

from dataclasses import dataclass

# Windows virtual-key codes for the numeric keypad. Letter keys stay on the
# main block because their vk values are outside this map.
VK_MAP = {
    96: "np0",
    97: "np1",
    98: "np2",
    99: "np3",
    100: "np4",
    101: "np5",
    102: "np6",
    103: "np7",
    104: "np8",
    105: "np9",
    106: "npmul",
    107: "npadd",
    109: "npsub",
    110: "npdot",
    111: "npdiv",
    144: "numlock",
}

ALIASES = {
    "escape": "esc",
    "return": "enter",
    "caps_lock": "caps",
    "page_up": "pgup",
    "page_down": "pgdn",
    "prior": "pgup",
    "next": "pgdn",
    "cmd_l": "cmd",
    "cmd_r": "cmd_r",
    "alt_l": "alt",
    "alt_gr": "alt_r",
    "alt_r": "alt_r",
    "ctrl_l": "ctrl",
    "ctrl_r": "ctrl_r",
    "control": "ctrl",
    "control_l": "ctrl",
    "control_r": "ctrl_r",
    "shift_l": "shift",
    "shift_r": "shift_r",
    "space": "space",
    "backspace": "backspace",
    "delete": "del",
}

MAIN = [
    [("esc", "Esc", 1.25), ("1", "1", 1), ("2", "2", 1), ("3", "3", 1), ("4", "4", 1), ("5", "5", 1), ("6", "6", 1), ("7", "7", 1), ("8", "8", 1), ("9", "9", 1), ("0", "0", 1), ("-", "-", 1), ("=", "=", 1), ("backspace", "BS", 1.7)],
    [("tab", "Tab", 1.5), ("q", "Q", 1), ("w", "W", 1), ("e", "E", 1), ("r", "R", 1), ("t", "T", 1), ("y", "Y", 1), ("u", "U", 1), ("i", "I", 1), ("o", "O", 1), ("p", "P", 1), ("[", "[", 1), ("]", "]", 1), ("\\", "\\", 1.2)],
    [("caps", "Caps", 1.75), ("a", "A", 1), ("s", "S", 1), ("d", "D", 1), ("f", "F", 1), ("g", "G", 1), ("h", "H", 1), ("j", "J", 1), ("k", "K", 1), ("l", "L", 1), (";", ";", 1), ("'", "'", 1), ("enter", "Enter", 1.95)],
    [("shift", "Shift", 2.25), ("z", "Z", 1), ("x", "X", 1), ("c", "C", 1), ("v", "V", 1), ("b", "B", 1), ("n", "N", 1), ("m", "M", 1), (",", ",", 1), (".", ".", 1), ("/", "/", 1), ("shift_r", "Shift", 2.45)],
    [("ctrl", "Ctrl", 1.4), ("alt", "Alt", 1.15), ("cmd", "Cmd", 1.15), ("space", "", 5.4), ("cmd_r", "Cmd", 1.15), ("alt_r", "Alt", 1.15), ("ctrl_r", "Ctrl", 1.4)],
]

NAV = [
    [("insert", "Ins", 1), ("home", "Home", 1), ("pgup", "PgUp", 1)],
    [("del", "Del", 1), ("end", "End", 1), ("pgdn", "PgDn", 1)],
    [("", "", 1), ("up", "↑", 1), ("", "", 1)],
    [("left", "←", 1), ("down", "↓", 1), ("right", "→", 1)],
    [("", "", 1), ("", "", 1), ("", "", 1)],
]

NUMPAD = [
    [("numlock", "Num", 1), ("npdiv", "/", 1), ("npmul", "*", 1), ("npsub", "-", 1)],
    [("np7", "7", 1), ("np8", "8", 1), ("np9", "9", 1), ("npadd", "+", 1)],
    [("np4", "4", 1), ("np5", "5", 1), ("np6", "6", 1), ("", "", 1)],
    [("np1", "1", 1), ("np2", "2", 1), ("np3", "3", 1), ("npenter", "Ent", 1)],
    [("np0", "0", 2.12), ("npdot", ".", 1), ("", "", 1)],
]

LAYOUTS = ("87", "98", "104", "108")


@dataclass(frozen=True)
class KeyCap:
    id: str
    label: str
    x: float
    y: float
    w: float
    h: float


def describe_key(key: object) -> str:
    vk = getattr(key, "vk", None)
    if isinstance(vk, int) and vk in VK_MAP:
        return VK_MAP[vk]
    char = getattr(key, "char", None)
    if isinstance(char, str) and char:
        return char.lower()
    name = getattr(key, "name", None)
    if not isinstance(name, str) or not name:
        name = str(key)
    name = name.replace("Key.", "").replace("KeyCode.", "").strip().lower()
    if len(name) == 1:
        return name
    return ALIASES.get(name, name)


def display_box(key: KeyCap, face_pet: bool) -> tuple[float, float, float, float]:
    if not face_pet:
        return key.x, key.y, key.w, key.h
    return 1 - (key.x + key.w), key.y, key.w, key.h


def _cells(rows: list[list[tuple[str, str, float]]]) -> tuple[list[tuple[str, str, float, int, float]], float, int]:
    cells: list[tuple[str, str, float, int, float]] = []
    width = 0.0
    for row_index, row in enumerate(rows):
        x = 0.0
        for key_id, label, key_w in row:
            if key_id:
                cells.append((key_id, label, x, row_index, key_w))
            x += key_w + 0.14
        width = max(width, x)
    return cells, width, len(rows)


def layout_keys(name: str) -> list[KeyCap]:
    layout = name if name in LAYOUTS else "87"
    blocks = [_cells(MAIN)]
    if layout in ("98", "108"):
        blocks.append(_cells(NAV))
    if layout in ("104", "108"):
        blocks.append(_cells(NUMPAD))

    placed: list[tuple[str, str, float, int, float]] = []
    offset = 0.0
    row_count = 1
    for cells, width, nrows in blocks:
        row_count = max(row_count, nrows)
        for key_id, label, x, row_index, key_w in cells:
            placed.append((key_id, label, x + offset, row_index, key_w))
        offset += width + 0.45
    total_w = max(offset - 0.45, 1)
    row_h = 1 / row_count
    keys: list[KeyCap] = []
    for key_id, label, x, row_index, key_w in placed:
        keys.append(
            KeyCap(
                id=key_id,
                label=label,
                x=x / total_w,
                y=row_index * row_h + row_h * 0.06,
                w=max(0.01, (key_w / total_w) * 0.9),
                h=row_h * 0.84,
            )
        )
    return keys


def scene_regions(width: int, height: int, face_pet: bool) -> dict[str, tuple[int, int, int, int]]:
    margin = max(10, int(width * 0.03))
    keyboard = (margin, int(height * 0.575), int(width * 0.68), int(height * 0.385))
    mouse = (int(width * 0.745), int(height * 0.645), int(width * 0.21), int(height * 0.285))
    if face_pet:
        keyboard = (int(width * 0.29), keyboard[1], keyboard[2], keyboard[3])
        mouse = (margin, mouse[1], mouse[2], mouse[3])
    return {
        "keyboard": keyboard,
        "mouse": mouse,
        "head": (int(width * 0.33), int(height * 0.02), int(width * 0.34), int(height * 0.42)),
        "character": (int(width * 0.10), int(height * 0.010), int(width * 0.80), int(height * 0.520)),
    }


def hit_key(
    keys: list[KeyCap],
    px: float,
    py: float,
    area: tuple[int, int, int, int],
    face_pet: bool,
) -> str | None:
    ax, ay, aw, ah = area
    if aw <= 0 or ah <= 0 or not (ax <= px <= ax + aw and ay <= py <= ay + ah):
        return None
    nx = (px - ax) / aw
    ny = (py - ay) / ah
    for key in keys:
        x, y, w, h = display_box(key, face_pet)
        if x <= nx <= x + w and y <= ny <= y + h:
            return key.id
    return None
