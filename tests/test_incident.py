import unittest
from sre.incident import measure


class Incident(unittest.TestCase):
    def test_offsets(self):
        self.assertEqual(measure([0, 3, 7, 9, 20], 1, 10000),
                         dict(detect=3, acknowledge=4, mitigate=9, recover=20,
                              failed=1, budget_fraction=.1))
        with self.assertRaises(ValueError):
            measure([1, 0, 2, 3, 4], 2, 1)
