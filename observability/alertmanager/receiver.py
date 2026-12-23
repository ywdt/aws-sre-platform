import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen
import ssl

root = "/var/run/secrets/kubernetes.io/serviceaccount/"
context = ssl.create_default_context(cafile=root + "ca.crt")


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        report = dict(at=datetime.now(timezone.utc).isoformat(), route=self.path,
                      alerts=[(a["labels"]["alertname"], a["status"], a["startsAt"])
                              for a in data["alerts"]])
        try:
            with open(root + "token") as token:
                req = Request("https://kubernetes.default.svc/api/v1/namespaces/tickets/pods",
                              headers={"Authorization": "Bearer " + token.read()})
            with urlopen(req, context=context, timeout=3) as response:
                report["pods"] = {p["metadata"]["name"]: p["status"]["phase"]
                                  for p in json.load(response)["items"]}
        except Exception as exc:
            report["diagnostic_error"] = type(exc).__name__
        print(json.dumps(report), flush=True)
        self.send_response(200)
        self.end_headers()


HTTPServer(("", 8080), Receiver).serve_forever()
