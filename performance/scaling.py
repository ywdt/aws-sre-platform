"""Compare autoscaler decisions with subsequently observed replicas."""
import json
import os
import sys
from pathlib import Path


def scaling(lines):
    samples = []
    for line in lines:
        if not line.strip():
            continue
        status = json.loads(line)
        current = status.get("currentReplicas")
        desired = status.get("desiredReplicas")
        if current and desired:
            samples.append((current, desired))
    if not samples:
        return {"samples": 0, "scaled_up": None}
    initial = samples[0][0]
    target = None
    scaled = False
    for current, desired in samples:
        if target is not None and current >= target:
            scaled = True
        if desired > current and desired > initial:
            target = desired if target is None else min(target, desired)
    return dict(samples=len(samples), initial=initial, peak=max(c for c, _ in samples),
                peak_desired=max(d for _, d in samples), scaled_up=scaled)


if __name__ == "__main__":
    with Path(sys.argv[1]).open() as stream:
        result = scaling(stream)
    print(json.dumps(result))
    if os.getenv("REQUIRE_SCALE") == "1" and not result["scaled_up"]:
        sys.exit("No observed scale-up following an HPA request")
