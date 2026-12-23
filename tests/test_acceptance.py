import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from backup.age import age
from check_pages import summary
from performance.scaling import scaling
from sre.incident import measure, write_metrics


class Acceptance(unittest.TestCase):
    def test_archive_clock(self):
        now = datetime(2026, 1, 2, tzinfo=timezone.utc)
        self.assertEqual(age("20260101000000", now), 86400)
        self.assertEqual(age("20251231235959", now), 86401)
        for bad in ("20260102000001", "20260101", "20261301000000"):
            with self.assertRaises(ValueError):
                age(bad, now)

    def test_drill_does_not_invent_ack_or_budget(self):
        log = "0 inject database\n110 mitigation\n126 recovered\n"
        result = summary(log, ("1970-01-01T00:01:00Z", "1970-01-01T00:02:15Z"))
        self.assertEqual((result["detect"], result["recover"], result["resolved_page"]),
                         (60, 126, 135))
        self.assertIsNone(result["acknowledge"])
        self.assertIsNone(result["budget_fraction"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "drill.prom"
            write_metrics(result, path)
            self.assertNotIn("acknowledge", path.read_text())
            self.assertIn('phase="recover"} 126', path.read_text())

    def test_bad_measurements(self):
        for failed, eligible in [(-1, None), (2, 1), (None, 10), (0, 0)]:
            with self.assertRaises(ValueError):
                measure([0, 1, None, 2, 3], failed, eligible)

    def test_report_separates_workloads_and_check_failures(self):
        with tempfile.TemporaryDirectory() as folder:
            files = []
            for mode, rate, checks in [("smoke", 5, 1), ("reservations", 80, 1), ("load", 50, .5)]:
                metrics = dict(http_reqs=dict(rate=rate), http_req_failed=dict(rate=0),
                               http_req_duration={"p(95)": 10, "p(99)": 15},
                               completion_ms={"p(95)": 500}, checks=dict(rate=checks))
                path = Path(folder) / (mode + ".json")
                path.write_text(json.dumps(dict(mode=mode, metrics=metrics)))
                files.append(str(path))
            report = subprocess.check_output([sys.executable, "performance/report.py", *files],
                                             text=True)
            self.assertIn("Highest passing read RPS: 5", report)
            self.assertIn("False", report)

    def test_rollout_health(self):
        for phase in ("Healthy", "Degraded"):
            script = """
source scripts/lab
k(){
    case "$*" in
      'rollout status '*) return 0 ;;
      'get hpa api '*) echo Rollout ;;
      'get rollouts.argoproj.io/api '*) echo "3 3 $PHASE" ;;
      *) exit 9 ;;
    esac
}
wait_app
"""
            run = subprocess.run(["bash", "-c", "PHASE=" + phase + script], capture_output=True)
            self.assertEqual(run.returncode, 0 if phase == "Healthy" else 1)

    def test_scaling_requires_decision_then_observation(self):
        def samples(*pairs):
            return scaling(json.dumps(dict(currentReplicas=c, desiredReplicas=d)) for c, d in pairs)

        self.assertIsNone(samples()["scaled_up"])
        self.assertFalse(samples((2, 2), (2, 4))["scaled_up"])
        self.assertFalse(samples((2, 2), (4, 4))["scaled_up"])
        self.assertTrue(samples((2, 2), (2, 4), (4, 4))["scaled_up"])

    def test_lab_guard_precedes_acceptance(self):
        script = """
kubectl(){
    if [[ $* == "config current-context" ]]; then echo unrelated; else exit 9; fi
}
source scripts/accept
"""
        run = subprocess.run(["bash", "-c", script], capture_output=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn(b"designated kind-sre-lab", run.stderr)
