import json
import socket
import unittest
from datetime import datetime
from http.client import HTTPResponse
from unittest.mock import patch

from check_pages import recovered
from observability.alertmanager import receiver


START = "2026-01-01T00:00:00Z"


def alert(status, start=START, **labels):
    return dict(status=status, startsAt=start, annotations={"description": "private"},
                labels=dict({"alertname": "DatabaseUnavailable", "namespace": "tickets",
                             "severity": "critical", "instance": "private"}, **labels))


class Webhook(unittest.TestCase):
    def setUp(self):
        self.snapshot = self.enterContext(patch.object(receiver, "pod_phases",
                                                      return_value={"db-0": "Running"}))
        self.output = self.enterContext(patch.object(receiver, "print"))

    def post(self, path, alerts):
        body = json.dumps(dict(alerts=alerts)).encode()
        headers = f"POST {path} HTTP/1.0\r\nContent-Length: {len(body)}\r\n\r\n"
        client, server = socket.socketpair()
        with client, server:
            client.settimeout(3)
            client.sendall(headers.encode() + body)
            receiver.Receiver(server, ("127.0.0.1", 0), None)
            with HTTPResponse(client) as response:
                response.begin()
                return response.status

    def test_page_and_recovery(self):
        for status in ("firing", "resolved"):
            self.assertEqual(self.post("/page", [alert(status)]), 200)
        lines = [call.args[0] for call in self.output.call_args_list]
        self.assertTrue(recovered(lines, datetime.fromisoformat(START)))
        self.assertFalse(recovered(lines[::-1], datetime.fromisoformat(START)))
        self.assertFalse(recovered(lines, datetime.fromisoformat("2026-01-02T00:00:00Z")))
        self.assertEqual(json.loads(lines[0])["pods"], {"db-0": "Running"})
        self.assertNotIn("private", lines[0])

    def test_diagnostic_failure_preserves_service_and_objective(self):
        self.snapshot.side_effect = TimeoutError("private")
        self.assertEqual(self.post("/ticket", [
            alert("firing", alertname="QueueStalled", severity="warning", service="worker"),
            alert("resolved", alertname="SlowBurn", severity="warning", objective="jobs"),
        ]), 200)
        line = self.output.call_args.args[0]
        report = json.loads(line)
        self.assertEqual(report["diagnostic_error"], "TimeoutError")
        self.assertEqual(report["alerts"][0]["service"], "worker")
        self.assertEqual(report["alerts"][1]["objective"], "jobs")
        self.assertNotIn("private", line)

    def test_invalid_requests_skip_diagnostics(self):
        self.assertEqual(self.post("/other", [alert("firing")]), 404)
        for invalid in ([], [{}], [alert("invalid")], [alert("firing", "bad")]):
            self.assertEqual(self.post("/page", invalid), 400)
        self.snapshot.assert_not_called()
        self.output.assert_not_called()

    def test_unrelated_notifications_do_not_verify_drill(self):
        lines = ["unstructured output"]
        for route, item in [
            ("/page", alert("firing")),
            ("/ticket", alert("resolved")),
            ("/page", alert("resolved", namespace="other")),
            ("/page", alert("resolved", "2026-01-01T00:01:00Z")),
            ("/page", alert("resolved", alertname="FastBurn")),
        ]:
            lines.append(json.dumps(dict(route=route, alerts=[item])))
        self.assertFalse(recovered(lines, datetime.fromisoformat(START)))
