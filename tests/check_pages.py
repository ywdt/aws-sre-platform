"""Match Alertmanager notifications from the guarded database drill."""
import json
import sys
from datetime import datetime


def recovered(lines, since):
    firing = set()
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
                firing.add(start)
            elif alert.get("status") == "resolved" and start in firing:
                return True
    return False


if __name__ == "__main__":
    sys.exit(0 if recovered(sys.stdin.readlines(), datetime.fromisoformat(sys.argv[1])) else 1)
