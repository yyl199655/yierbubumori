from __future__ import annotations

import unittest

from yierbubu.keys import describe_key, display_box, hit_key, layout_keys


class _Key:
    def __init__(self, char=None, name=None, vk=None):
        self.char = char
        self.name = name
        self.vk = vk


class KeyLayoutTests(unittest.TestCase):
    def test_layouts_grow_by_cluster(self):
        base = {key.id for key in layout_keys("87")}
        nav = {key.id for key in layout_keys("98")}
        pad = {key.id for key in layout_keys("104")}
        full = {key.id for key in layout_keys("108")}
        self.assertIn("space", base)
        self.assertIn("a", base)
        self.assertNotIn("home", base)
        self.assertIn("home", nav)
        self.assertNotIn("np5", nav)
        self.assertIn("np5", pad)
        self.assertNotIn("home", pad)
        self.assertTrue({"home", "np5"} <= full)

    def test_reverse_mirrors_and_stays_hittable(self):
        keys = layout_keys("87")
        space = next(key for key in keys if key.id == "space")
        x, _y, w, _h = display_box(space, True)
        self.assertAlmostEqual(x + w, 1 - space.x, places=5)
        area = (0, 0, 100, 100)
        forward = hit_key(keys, space.x * 100 + 1, space.y * 100 + 1, area, False)
        mirrored = display_box(space, True)
        backward = hit_key(keys, mirrored[0] * 100 + 1, mirrored[1] * 100 + 1, area, True)
        self.assertEqual(forward, "space")
        self.assertEqual(backward, "space")

    def test_describe_key_prefers_numpad_vk(self):
        self.assertEqual(describe_key(_Key(char="a", name="a")), "a")
        self.assertEqual(describe_key(_Key(vk=101)), "np5")
        self.assertEqual(describe_key(_Key(name="caps_lock")), "caps")


if __name__ == "__main__":
    unittest.main()
