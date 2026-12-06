import unittest

from tooling.ci.text_helpers import clamp, initials


class ClampTest(unittest.TestCase):
    def test_clamps_to_inclusive_range(self):
        for value, low, high, expected in (
            (-5, 0, 10, 0),
            (0, 0, 10, 0),
            (5, 0, 10, 5),
            (10, 0, 10, 10),
            (15, 0, 10, 10),
            (5, 3, 3, 3),
        ):
            with self.subTest(value=value, low=low, high=high):
                self.assertEqual(clamp(value, low, high), expected)


class InitialsTest(unittest.TestCase):
    def test_uses_whitespace_separated_words(self):
        for name, expected in (
            ("", ""),
            (" \t\n", ""),
            ("ada lovelace", "AL"),
            ("  ada  lovelace ", "AL"),
            ("ada\tlovelace", "AL"),
        ):
            with self.subTest(name=name):
                self.assertEqual(initials(name), expected)
