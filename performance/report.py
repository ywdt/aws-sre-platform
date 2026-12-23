import sys
import json
from pathlib import Path

print("| run | RPS | p95 ms | p99 ms | failure % | threshold pass |")
print("|---|---:|---:|---:|---:|---|")
best = 0
for file in sys.argv[1:]:
    data = json.loads(Path(file).read_text())
    if "metrics" not in data:
        continue
    m = data["metrics"]
    rate = m["http_reqs"]["rate"]
    p95, p99 = [m["http_req_duration"][p] for p in ("p(95)", "p(99)")]
    failed = m["http_req_failed"]["value"]
    ok = p95 <= 300 and p99 <= 1000 and failed <= .001
    if ok:
        best = max(best, rate)
    print(f"| {Path(file).stem} | {rate:.2f} | {p95:.2f} | {p99:.2f} | {100*failed:.3f} | {ok} |")
print(f"\nHighest passing observed RPS: {best or 'none'}")
