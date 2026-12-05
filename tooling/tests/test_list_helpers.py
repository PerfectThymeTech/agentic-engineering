import unittest

from tooling.ci.list_helpers import last_item


class LastItemTests(unittest.TestCase):
    def test_empty_list_returns_none(self):
        self.assertIsNone(last_item([]))

    def test_returns_final_element_even_when_falsy(self):
        self.assertEqual(last_item([1, 0]), 0)
