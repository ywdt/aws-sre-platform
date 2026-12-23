import argparse
import json
from pathlib import Path

events = ["start", "detect", "ack", "mitigate", "recover"]


def measure(times, failed, eligible):
    if len(times) != 5 or sorted(times) != times or not 0 <= failed <= eligible or eligible <= 0:
        raise ValueError("Provide ordered epoch seconds and valid 30-day eligible count")
    start, detect, ack, mitigate, recover = times
    return dict(detect=detect-start, acknowledge=ack-detect, mitigate=mitigate-start,
                recover=recover-start, failed=failed, budget_fraction=failed/(eligible*.001))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in events + ["failed", "eligible30d"]:
        parser.add_argument(key, type=int)
    args = vars(parser.parse_args())
    result = measure([args[k] for k in events], args["failed"], args["eligible30d"])
    print(json.dumps(result, indent=2))
    Path("incident.prom").write_text("".join(
        f'incident_seconds{{phase="{key}"}} {result[key]}\n'
        for key in ("detect", "acknowledge", "mitigate", "recover")))
