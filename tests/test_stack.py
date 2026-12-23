import json
import unittest
from contextlib import nullcontext
from unittest.mock import patch
from urllib.parse import unquote_plus

from scripts import stack


class Stack(unittest.TestCase):
    def test_correlated_evidence(self):
        trace = "1" * 32
        urls = []

        def fetch(url, headers=None):
            urls.append(unquote_plus(url))
            if "/api/v1/rules" in url:
                return {"data": {"groups": [{"name": "tickets", "rules": [{"health": "ok"}]}]}}, {}
            if "/api/tickets" in url:
                self.assertEqual(headers["x-request-id"], "example-request")
                return [], {"x-trace-id": trace}
            if "/api/traces/" in url:
                return {"batches": [{}]}, {}
            if "/api/dashboards/" in url:
                self.assertTrue(headers["Authorization"].startswith("Basic "))
                return {"dashboard": {"panels": [{}]}}, {}
            return {"data": {"result": [{}]}}, {}

        secret = json.dumps({"data": {"admin-user": "", "admin-password": ""}})
        with (
            patch.dict(stack.os.environ, LOGS="1", TRACE="1", GRAFANA="true"),
            patch.object(stack, "forward", side_effect=lambda name, *_: nullcontext(name)),
            patch.object(stack, "fetch", side_effect=fetch),
            patch.object(stack, "uuid4", return_value="example-request"),
            patch.object(stack.subprocess, "run"),
            patch.object(stack.subprocess, "check_output", return_value=secret),
            patch("builtins.print"),
        ):
            stack.main()
        self.assertIn("tempo/api/traces/" + trace, urls)
        self.assertTrue(any("loki" in url and "example-request" in url for url in urls))
        self.assertEqual(sum("/api/dashboards/" in url for url in urls), 3)

    def test_no_samples_is_not_success(self):
        with patch.object(stack.time, "sleep"), self.assertRaises(RuntimeError):
            stack.wait_for("missing scrape", lambda: [])
