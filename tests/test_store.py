import sqlite3
import unittest
from applications.store import initialize, process, reserve


class Store(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.q = lambda sql, args=(): self.db.execute(sql.replace("%s", "?"), args)
        initialize(self.q)
        self.addCleanup(self.db.close)

    def test_replay(self):
        rid = reserve(self.q, 1, "abc", "", "")
        self.assertEqual(rid, reserve(self.q, 1, "abc", "", ""))
        with self.assertRaises(ValueError):
            reserve(self.q, 2, "abc", "", "")
        with self.assertRaises(KeyError):
            reserve(self.q, 3, "abc", "", "")

    def test_inventory(self):
        for i in range(81):
            reserve(self.q, 2, str(i), "", "")
        for _ in range(80):
            self.assertEqual(process(self.q, "")[0], "confirmed")
        self.assertEqual(process(self.q, "")[0], "sold_out")
        self.assertIsNone(process(self.q, ""))
