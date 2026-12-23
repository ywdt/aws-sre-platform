"""Generate promtool cases directly from Helm's rendered canary query."""
import json
import subprocess
from textwrap import dedent

manifest = subprocess.check_output([
    "helm", "template", "tickets", "helm/tickets", "-n", "tickets",
    "-f", "kubernetes/local/values.yaml", "--set", "canary=true",
    "--show-only", "templates/analysis.yaml",
], text=True)
query = dedent(manifest.split("query: |", 1)[1]).replace("{{args.hash}}", "new").strip()


def counter(hash_value, outcome, step):
    return {"series": 'ticket_requests_total{namespace="tickets",service="api",'
            f'rollout_hash="{hash_value}",result="{outcome}"}}',
            "values": f"0+{step}x8"}


tests = []
for name, good, bad, expected in [
    ("healthy revision", 10, 0, 1),
    ("errors on candidate", 9, 1, 0.9),
    ("insufficient traffic", 1, 0, 0),
    ("missing candidate", None, None, 0),
]:
    series = [counter("stable", "good", 1000)]
    if good is not None:
        series.extend([counter("new", "good", good), counter("new", "bad", bad)])
    tests.append(dict(name=name, interval="15s", input_series=series, promql_expr_test=[
        dict(expr=query, eval_time="2m", exp_samples=[dict(labels="{}", value=expected)])
    ]))
print(json.dumps(dict(tests=tests)))
