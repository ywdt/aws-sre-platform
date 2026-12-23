import json
import unittest
from pathlib import Path
from observability.prometheus.build import spec


class Rules(unittest.TestCase):
    def test_published_rules(self):
        self.assertEqual(spec, json.loads(Path("observability/prometheus/rules.json").read_text()))
        rules = spec["groups"][0]["rules"]
        for window in ("5m", "30m", "1h", "6h", "30d"):
            objectives = {r["labels"]["objective"] for r in rules
                          if r.get("record") == "sli:good"+window}
            self.assertEqual(objectives, {"availability", "p95", "p99", "jobs"})
