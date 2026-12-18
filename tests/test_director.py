from __future__ import annotations

import random
import unittest

from yierbubu.director import Director
from yierbubu.keys import layout_keys


class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.keys = layout_keys("87")
        self.director = Director(rng=random.Random(1))
        self.director.start(0)

    def tick(self, now, **kwargs):
        self.director.tick(
            now,
            self.keys,
            night=kwargs.get("night", False),
            short_pool=kwargs.get("short", ("tea", "noodles")),
            long_pool=kwargs.get("long", ("phone", "read")),
            sleep_id=kwargs.get("sleep", "rest"),
        )

    def test_short_idle_can_roll_once(self):
        self.director.rng.random = lambda: 0.1
        self.director.short_delay = 25
        self.tick(25)
        self.assertEqual(self.director.mode, "short")
        self.assertIn(self.director.sticker_id, ("tea", "noodles"))
        rolled = self.director.sticker_id
        self.tick(26)
        self.assertEqual(self.director.sticker_id, rolled)

    def test_input_wakes_long_idle_but_not_a_pinned_sticker(self):
        self.tick(130)
        self.assertEqual(self.director.mode, "long")
        self.assertEqual(self.director.sticker_id, "phone")
        self.director.key_down("a", 131)
        self.assertEqual(self.director.mode, "work")
        self.assertIsNone(self.director.sticker_id)

        self.director.play("noodles", 140, 3, pin=True)
        self.director.key_down("b", 141)
        self.assertEqual(self.director.sticker_id, "noodles")
        self.director.key_up("b")
        self.tick(144)
        self.assertIsNone(self.director.sticker_id)

    def test_long_idle_alternates_then_deep_sleep(self):
        self.tick(120)
        self.assertEqual(self.director.sticker_id, "phone")
        self.director.wake(200)
        self.tick(330)
        self.assertEqual(self.director.sticker_id, "read")
        self.tick(200 + 480)
        self.assertEqual(self.director.mode, "sleep")
        self.assertEqual(self.director.sticker_id, "rest")

    def test_night_sleeps_at_two_minutes(self):
        self.tick(120, night=True)
        self.assertEqual(self.director.mode, "sleep")

    def test_fast_typing_sweats_and_hands_follow(self):
        for index in range(14):
            self.director.key_down("f", index / 10)
            self.director.key_up("f")
        self.tick(1.4)
        self.assertGreater(self.director.sweat, 0.4)
        self.director.key_down("a", 1.5)
        self.tick(1.6)
        self.assertLess(self.director.hands[0][0], 0.45)


if __name__ == "__main__":
    unittest.main()
