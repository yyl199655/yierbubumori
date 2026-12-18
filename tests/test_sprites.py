from __future__ import annotations

import unittest

from yierbubu.sprites import exit_kick, exit_slot, switch_poses


class SpriteTimelineTests(unittest.TestCase):
    def test_switch_reaches_the_high_five(self):
        frames = [pose.frame for pose in switch_poses(2_000, "一二", "布布")]
        self.assertTrue(any(16 <= frame <= 30 for frame in frames))

    def test_incoming_character_hops_in_before_the_high_five(self):
        frames = [pose.frame for pose in switch_poses(400, "一二", "布布")]
        self.assertTrue(any(8 <= frame <= 15 for frame in frames))

    def test_exit_uses_each_characters_row(self):
        self.assertIsNone(exit_slot(100, "一二"))
        self.assertEqual(exit_slot(160, "一二"), 0)
        self.assertEqual(exit_slot(2_700, "一二"), 19)
        self.assertEqual(exit_slot(160, "布布"), 20)
        self.assertEqual(exit_slot(2_700, "布布"), 39)
        self.assertEqual(exit_kick(100), 0)
        self.assertGreater(exit_kick(2_200), 0.5)


if __name__ == "__main__":
    unittest.main()
