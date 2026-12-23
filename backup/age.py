"""Age of a verified CronJob dump, measured from its UTC start time."""
import sys
from datetime import datetime, timezone


def age(stamp, now):
    if len(stamp) != 14 or not stamp.isdigit():
        raise ValueError("Expected YYYYMMDDHHMMSS")
    start = datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    if now < start:
        raise ValueError("Archive timestamp is in the future")
    return int((now - start).total_seconds())


if __name__ == "__main__":
    seconds = age(sys.argv[1], datetime.now(timezone.utc))
    print(f"Verified archive {sys.argv[1]} UTC, recovery point age {seconds}s")
    if seconds > 86400:
        sys.exit("Recovery point exceeds the 24-hour target")
