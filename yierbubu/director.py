from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field

from .keys import KeyCap


SHORT_MIN = 25.0
SHORT_MAX = 45.0
LONG_IDLE = 120.0
DEEP_IDLE = 480.0
NIGHT_IDLE = 120.0
SHORT_CHANCE = 0.35
SHORT_COOLDOWN = 180.0


@dataclass
class Director:
    """Idle timeline and the live typing/mouse pose. No Qt types."""

    rng: random.Random = field(default_factory=random.Random)
    last_input: float = 0.0
    mode: str = "work"
    sticker_id: str | None = None
    sticker_until: float = 0.0
    loop_sticker: bool = False
    pinned: bool = False
    short_delay: float = 35.0
    short_rolled: bool = False
    cooldown_until: float = 0.0
    long_index: int = 0
    pressed: set[str] = field(default_factory=set)
    flashes: dict[str, float] = field(default_factory=dict)
    projections: dict[str, float] = field(default_factory=dict)
    buttons: set[str] = field(default_factory=set)
    pad: tuple[float, float] = (0.55, 0.45)
    hands: tuple[tuple[float, float], tuple[float, float]] = ((0.40, 0.50), (0.60, 0.50))
    look: float = 0.0
    sweat: float = 0.0
    rub: float = 0.0
    rub_x: float = 0.0
    wheel: float = 0.0
    key_times: deque[float] = field(default_factory=deque)
    _clock: float = 0.0

    def start(self, now: float) -> None:
        self.last_input = now
        self._clock = now
        self.short_delay = self.rng.uniform(SHORT_MIN, SHORT_MAX)

    def wake(self, now: float) -> None:
        self.last_input = now
        self.short_rolled = False
        self.short_delay = self.rng.uniform(SHORT_MIN, SHORT_MAX)
        if self.pinned and now < self.sticker_until:
            return
        if self.mode != "work" or self.sticker_id:
            self.mode = "work"
            self.sticker_id = None
            self.loop_sticker = False
            self.pinned = False

    def key_down(self, key_id: str, now: float) -> None:
        if not key_id:
            return
        self.wake(now)
        self.pressed.add(key_id)
        self.projections[key_id] = now
        self.key_times.append(now)

    def key_up(self, key_id: str) -> None:
        self.pressed.discard(key_id)

    def flash(self, key_id: str, now: float) -> None:
        if key_id:
            self.flashes[key_id] = now + 0.16
            self.projections[key_id] = now
            self.key_times.append(now)

    def click(self, button: str, pressed: bool, now: float) -> None:
        self.wake(now)
        if pressed:
            self.buttons.add(button)
        else:
            self.buttons.discard(button)

    def move_pad(self, dx: float, dy: float, now: float) -> None:
        if abs(dx) > 80:
            dx = 80 if dx > 0 else -80
        if abs(dy) > 80:
            dy = 80 if dy > 0 else -80
        if abs(dx) >= 6 or abs(dy) >= 6:
            self.wake(now)
        x = min(1.0, max(0.0, self.pad[0] + dx / 480))
        y = min(1.0, max(0.0, self.pad[1] + dy / 480))
        self.pad = (x, y)

    def scroll(self, dy: float, now: float) -> None:
        self.wake(now)
        self.wheel += dy

    def rub_head(self, amount: float, direction: float) -> None:
        self.rub = max(self.rub, min(1.0, amount))
        self.rub_x = max(-1.0, min(1.0, direction))

    def play(self, sticker_id: str, now: float, seconds: float, *, loop: bool = False, pin: bool = False) -> None:
        self.sticker_id = sticker_id
        self.sticker_until = now + seconds
        self.loop_sticker = loop
        self.pinned = pin
        self.mode = "short" if pin else self.mode

    def tick(
        self,
        now: float,
        keys: list[KeyCap],
        *,
        night: bool,
        short_pool: tuple[str, ...],
        long_pool: tuple[str, ...],
        sleep_id: str | None,
    ) -> None:
        dt = 0.033 if self._clock <= 0 else min(0.1, max(0.0, now - self._clock))
        self._clock = now
        self._expire_flashes(now)
        self.projections = {key_id: started for key_id, started in self.projections.items() if now - started < 0.42}
        self._update_sweat(now)
        self._update_pose(keys, dt)
        self.rub *= 0.92 if dt < 0.05 else max(0.0, 1 - dt * 3)

        if self.pinned:
            if now >= self.sticker_until:
                self.pinned = False
                self.sticker_id = None
                self.loop_sticker = False
                self.mode = "work"
            return

        if self.sticker_id and not self.loop_sticker and now >= self.sticker_until:
            self.sticker_id = None
            if self.mode == "short":
                self.mode = "work"

        idle = now - self.last_input
        if sleep_id and ((night and idle >= NIGHT_IDLE) or idle >= DEEP_IDLE):
            if self.mode != "sleep":
                self.mode = "sleep"
                self.sticker_id = sleep_id
                self.loop_sticker = True
            return
        if idle >= LONG_IDLE:
            if self.mode != "long" and long_pool:
                self.mode = "long"
                self.sticker_id = long_pool[self.long_index % len(long_pool)]
                self.long_index += 1
                self.loop_sticker = True
            return
        if self.mode == "work" and idle >= self.short_delay and not self.short_rolled:
            self.short_rolled = True
            if short_pool and now >= self.cooldown_until and self.rng.random() < SHORT_CHANCE:
                self.mode = "short"
                self.sticker_id = self.rng.choice(short_pool)
                self.loop_sticker = False
                self.sticker_until = now + 3.2
                self.cooldown_until = now + SHORT_COOLDOWN

    def _expire_flashes(self, now: float) -> None:
        expired = [key_id for key_id, until in self.flashes.items() if until <= now]
        for key_id in expired:
            del self.flashes[key_id]

    def _update_sweat(self, now: float) -> None:
        while self.key_times and now - self.key_times[0] > 3:
            self.key_times.popleft()
        self.sweat = min(1.0, max(0.0, (len(self.key_times) - 8) / 10))

    def _update_pose(self, keys: list[KeyCap], dt: float) -> None:
        by_id = {key.id: key for key in keys}
        active = [by_id[key_id] for key_id in self.pressed if key_id in by_id]
        left = [key for key in active if (key.x + key.w / 2) < 0.48]
        right = [key for key in active if (key.x + key.w / 2) >= 0.48]
        target_l = _center(left[-1]) if left else (0.40, 0.52)
        target_r = _center(right[-1]) if right else (0.60, 0.52)
        blend = min(1.0, dt * 12)
        self.hands = (_lerp(self.hands[0], target_l, blend), _lerp(self.hands[1], target_r, blend))
        if active:
            look_target = sum(key.x + key.w / 2 for key in active) / len(active) * 2 - 1
        else:
            look_target = self.pad[0] * 2 - 1
        self.look = self.look + (max(-1.0, min(1.0, look_target)) - self.look) * blend


def _center(key: KeyCap) -> tuple[float, float]:
    return key.x + key.w / 2, key.y + key.h / 2


def _lerp(a: tuple[float, float], b: tuple[float, float], t: float) -> tuple[float, float]:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
