"""Read back real monitoring data using local, ephemeral port forwards."""
import base64
import json
import os
import subprocess
import time
from contextlib import contextmanager
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, HTTPRedirectHandler, Request, build_opener
from uuid import uuid4


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


http = build_opener(ProxyHandler({}), LocalOnly())
kubectl = ["kubectl", "--context", "kind-sre-lab"]


@contextmanager
def forward(service, port, namespace="monitoring"):
    cmd = kubectl + ["-n", namespace, "port-forward", "--address", "127.0.0.1",
                     "svc/" + service, ":" + str(port), "--pod-running-timeout=60s"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as proc:
        try:
            line = proc.stdout.readline()
            if not line.startswith("Forwarding from 127.0.0.1:"):
                raise RuntimeError(f"Cannot forward {service}")
            yield "http://" + line.split()[2]
        finally:
            proc.terminate()


def fetch(url, headers=None):
    with http.open(Request(url, headers=headers or {}), timeout=6) as response:
        return json.load(response), response.headers


def wait_for(name, check):
    for _ in range(24):
        try:
            if check():
                print("Verified", name)
                return
        except (HTTPError, URLError, TimeoutError):
            pass
        time.sleep(5)
    raise RuntimeError("No evidence for " + name)


def main():
    subprocess.run(["bash", "-c", "source scripts/lab; lab"], check=True)
    with forward("mon-kube-prometheus-stack-prometheus", 9090) as prom:
        def query(expr):
            url = prom + "/api/v1/query?" + urlencode({"query": expr})
            return fetch(url)[0]["data"]["result"]

        for service in ("api", "worker"):
            expr = 'up{namespace="tickets",service="' + service + '"} == 1'
            wait_for(service + " scrape", lambda: query(expr))
        wait_for("ticket rules", lambda: any(
            g["name"] == "tickets" and g["rules"] and all(r["health"] == "ok" for r in g["rules"])
            for g in fetch(prom + "/api/v1/rules")[0]["data"]["groups"]))
    correlation = str(uuid4())
    with forward("api", 8080, "tickets") as api:
        _, headers = fetch(api + "/api/tickets", {"x-request-id": correlation})
        trace = headers["x-trace-id"]
    if os.getenv("TRACE", "1") == "1":
        if not trace or len(trace) != 32 or not int(trace, 16):
            raise ValueError("Missing API trace")
        with forward("tempo", 3200) as tempo:
            def trace_found():
                data, _ = fetch(tempo + "/api/traces/" + trace, {"Accept": "application/json"})
                return data.get("batches") or data.get("resourceSpans")

            wait_for("Tempo trace", trace_found)
    if os.getenv("LOGS") == "1":
        with forward("loki", 3100) as loki:
            pattern = '{pod=~"api-.+"} |= "' + correlation + '"'
            url = loki + "/loki/api/v1/query_range?" + urlencode({"query": pattern})
            wait_for("correlated Loki entry", lambda: fetch(url)[0]["data"]["result"])
    if os.getenv("GRAFANA", "true") == "true":
        with forward("mon-grafana", 80) as grafana:
            raw = subprocess.check_output(kubectl + ["-n", "monitoring", "get", "secret",
                                                     "mon-grafana", "-o", "json"])
            data = json.loads(raw)["data"]
            auth = b":".join(base64.b64decode(data[k]) for k in ("admin-user", "admin-password"))
            headers = {"Authorization": "Basic " + base64.b64encode(auth).decode()}
            for name in ("application", "objectives", "infrastructure"):
                url = grafana + "/api/dashboards/uid/tickets-" + name
                wait_for("Grafana " + name, lambda: fetch(url, headers)[0]["dashboard"]["panels"])


if __name__ == "__main__":
    main()
