import argparse
import json
from pathlib import Path

events = ["start", "detect", "ack", "mitigate", "recover"]


def measure(times, failed=None, eligible=None):
    if len(times) != 5:
        raise ValueError("Provide five incident timestamps")
    start, detect, ack, mitigate, recover = times
    if not 0 <= start <= mitigate <= recover or detect < start or (ack is not None and ack < detect):
        raise ValueError("Invalid timeline")
    if (failed is not None and failed < 0) or (
        eligible is not None and (failed is None or not 0 <= failed <= eligible or eligible <= 0)
    ):
        raise ValueError("Invalid incident failures or 30-day eligible count")
    return dict(detect=detect-start, acknowledge=None if ack is None else ack-detect,
                mitigate=mitigate-start, recover=recover-start, failed=failed,
                budget_fraction=None if eligible is None else failed/(eligible*.001))


def write_metrics(result, path):
    path.write_text("".join(
        f'incident_seconds{{phase="{key}"}} {result[key]}\n'
        for key in ("detect", "acknowledge", "mitigate", "recover") if result[key] is not None))


def optional(value):
    return None if value == "unknown" else int(value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in events:
        parser.add_argument(key, type=optional if key == "ack" else int)
    for key in ("failed", "eligible30d"):
        parser.add_argument(key, type=optional, nargs="?")
    args = vars(parser.parse_args())
    result = measure([args[k] for k in events], args["failed"], args["eligible30d"])
    print(json.dumps(result, indent=2))
    write_metrics(result, Path("incident.prom"))
