from __future__ import annotations

import unittest

from yierbubu.stickers import load_stickers, with_tag


class StickerCatalogTests(unittest.TestCase):
    def test_first_ten_are_grouped(self):
        stickers = load_stickers()
        self.assertEqual(len(stickers), 10)
        self.assertEqual(with_tag(stickers, "sleep"), ("rest",))
        self.assertEqual(set(with_tag(stickers, "long")), {"phone", "read"})
        for sticker in stickers:
            self.assertTrue(sticker.path.exists(), sticker.file)


if __name__ == "__main__":
    unittest.main()
