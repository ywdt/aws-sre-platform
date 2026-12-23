"""Match Alertmanager notifications from the guarded database drill."""
import json
import sys
from datetime import datetime
from pathlib import Path


def match_pages(lines, since):
    firing = {}
    for line in lines:
        try:
            report = json.loads(line)
        except ValueError:
            continue
        if not isinstance(report, dict) or report.get("route") != "/page":
            continue
        for alert in report.get("alerts", []):
            if not isinstance(alert, dict) or alert.get("alertname") != "DatabaseUnavailable":
                continue
            if alert.get("namespace") != "tickets" or alert.get("severity") != "critical":
                continue
            try:
                start = datetime.fromisoformat(alert["startsAt"])
                if start < since:
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            if alert.get("status") == "firing":
                firing.setdefault(start, report.get("at"))
            elif alert.get("status") == "resolved" and start in firing:
                return firing[start], report.get("at")
    return None


def recovered(lines, since):
    return match_pages(lines, since) is not None


def summary(log, pair):
    from sre.incident import measure

    stamps = {}
    for line in log.splitlines():
        timestamp, event, *_ = line.split()
        stamps[event] = int(timestamp)
    detect, resolved = [int(datetime.fromisoformat(t).timestamp()) for t in pair]
    if resolved < detect:
        raise ValueError("Resolution preceded notification")
    start = stamps["inject"]
    result = measure([start, detect, None, stamps["mitigation"], stamps["recovered"]])
    return dict(result, resolved_page=resolved-start, origin="fault injection")


if __name__ == "__main__":
    pair = match_pages(sys.stdin.readlines(), datetime.fromisoformat(sys.argv[1]))
    if not pair:
        sys.exit(1)
    if len(sys.argv) == 2:
        sys.exit(0)
    report = summary(Path(sys.argv[2]).read_text(), pair)
    Path(sys.argv[2]).with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
