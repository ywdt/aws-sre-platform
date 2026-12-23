import json
from pathlib import Path

objectives = {
    "availability": ("ticket_requests_total", 'result="good"', .999),
    "p95": ("ticket_http_seconds_bucket", 'le="0.3"', .95),
    "p99": ("ticket_http_seconds_bucket", 'le="1.0"', .99),
    "jobs": ("ticket_jobs_total", 'result="good"', .995),
}
rules = []
for name, (metric, good, target) in objectives.items():
    labels = {"objective": name}
    for window in ("5m", "30m", "1h", "6h", "30d"):
        def count(match):
            return f'sum(increase({metric}{{namespace="tickets",{match}}}[{window}]))'

        denominator = count('le="+Inf"' if metric.endswith("bucket") else "")
        fraction = f'{count(good)} / ({denominator} > 0)'
        rules.append(dict(record="sli:good"+window, expr=fraction, labels=labels))
        rules.append(dict(record="slo:burn"+window, labels=labels,
                          expr=f'(1 - sli:good{window}{{objective="{name}"}}) / (1 - {target})'))
rules.append(dict(record="slo:remaining", expr="1 - slo:burn30d"))
for alert, expr, severity, duration in [
    ("FastBurn", "slo:burn1h > 14.4 and slo:burn5m > 14.4", "critical", "1m"),
    ("SlowBurn", "slo:burn6h > 6 and slo:burn30m > 6", "warning", "5m"),
    ("TelemetryMissing",
     'absent(up{namespace="tickets",service="api"}) or '
     'absent(up{namespace="tickets",service="worker"}) or '
     'max by(namespace,service) (up{namespace="tickets",service=~"api|worker"}) == 0',
     "critical", "1m"),
    ("DatabaseUnavailable", 'kube_statefulset_status_replicas_ready{namespace="tickets",statefulset="db"} < 1', "critical", "30s"),
    ("QueueStalled",
     'max by(namespace) (queue_depth{namespace="tickets",service="api"}) > 0 '
     'unless sum by(namespace) (increase(ticket_jobs_total{namespace="tickets",'
     'service="worker",result="good"}[2m])) > 0', "warning", "5m"),
]:
    rules.append({"alert": alert, "expr": expr, "labels": {"severity": severity}, "for": duration})
spec = {"groups": [dict(name="tickets", interval="30s", rules=rules)]}
if __name__ == "__main__":
    print(json.dumps(dict(apiVersion="monitoring.coreos.com/v1", kind="PrometheusRule",
                          metadata=dict(name="tickets", labels=dict(release="mon")), spec=spec)))
    Path(__file__).with_name("rules.json").write_text(json.dumps(spec, indent=2)+"\n")
