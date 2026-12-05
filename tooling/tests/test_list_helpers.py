import unittest

from tooling.ci.list_helpers import average, last_item


class LastItemTests(unittest.TestCase):
    def test_empty_list_returns_none(self):
        self.assertIsNone(last_item([]))

    def test_returns_final_element_even_when_falsy(self):
        self.assertEqual(last_item([1, 0]), 0)


class AverageTests(unittest.TestCase):
    def test_empty_list_returns_zero_as_float(self):
        result = average([])
        self.assertIsInstance(result, float)
        self.assertEqual(result, 0.0)

    def test_nonempty_list_returns_arithmetic_mean(self):
        self.assertEqual(average([1.0, 2.0]), 1.5)
