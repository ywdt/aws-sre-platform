import sys
import json
from pathlib import Path

print("| run | RPS | p95 ms | p99 ms | failure % | completion p95 ms | threshold pass |")
print("|---|---:|---:|---:|---:|---:|---|")
best = 0
for file in sys.argv[1:]:
    data = json.loads(Path(file).read_text())
    if "metrics" not in data:
        continue
    m = data["metrics"]
    rate = m["http_reqs"]["rate"]
    p95, p99 = [m["http_req_duration"][p] for p in ("p(95)", "p(99)")]
    failures = m["http_req_failed"]
    failed = failures.get("rate", failures.get("value"))
    completion = m.get("completion_ms", {}).get("p(95)")
    checks = m.get("checks", {}).get("rate", 0)
    writes = data.get("mode") == "reservations"
    ok = p95 <= 300 and p99 <= 1000 and failed <= .001
    if "mode" in data:
        ok = ok and checks == 1 and (not writes or completion is not None)
    if ok and not writes:
        best = max(best, rate)
    latency = "-" if completion is None else f"{completion:.2f}"
    print(f"| {Path(file).stem} | {rate:.2f} | {p95:.2f} | {p99:.2f} | {100*failed:.3f} | {latency} | {ok} |")
print(f"\nHighest passing read RPS: {best or 'none'}")
