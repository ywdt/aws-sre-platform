import json
import ssl
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen

root = "/var/run/secrets/kubernetes.io/serviceaccount/"
MAX_BODY = 1024 * 1024


def pod_phases():
    context = ssl.create_default_context(cafile=root + "ca.crt")
    with open(root + "token") as token:
        req = Request("https://kubernetes.default.svc/api/v1/namespaces/tickets/pods",
                      headers={"Authorization": "Bearer " + token.read().strip()})
    with urlopen(req, context=context, timeout=3) as response:
        return {p["metadata"]["name"]: p["status"]["phase"]
                for p in json.load(response)["items"]}


def summarize(alert):
    labels = alert["labels"]
    status = alert["status"]
    start = alert["startsAt"]
    if status not in ("firing", "resolved") or not labels["alertname"]:
        raise ValueError("Invalid alert")
    datetime.fromisoformat(start)
    summary = {key: labels[key] for key in
               ("alertname", "namespace", "service", "severity", "objective") if key in labels}
    if not all(isinstance(value, str) for value in summary.values()):
        raise ValueError("Invalid labels")
    return dict(summary, status=status, startsAt=start)


class Receiver(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        # Keep request paths and raw webhook content out of incident logs.
        pass

    def do_POST(self):
        if self.path not in ("/page", "/ticket"):
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size > MAX_BODY:
                self.send_error(413)
                return
            if size <= 0:
                raise ValueError("Missing body")
            alerts = json.loads(self.rfile.read(size))["alerts"]
            if not isinstance(alerts, list) or not alerts:
                raise ValueError("Missing alerts")
            report = dict(at=datetime.now(timezone.utc).isoformat(), route=self.path,
                          alerts=[summarize(alert) for alert in alerts])
        except (KeyError, TypeError, ValueError, RecursionError):
            self.send_error(400)
            return
        try:
            report["pods"] = pod_phases()
        except Exception as exc:
            report["diagnostic_error"] = type(exc).__name__
        print(json.dumps(report), flush=True)
        self.send_response(200)
        self.end_headers()


if __name__ == "__main__":
    HTTPServer(("", 8080), Receiver).serve_forever()
