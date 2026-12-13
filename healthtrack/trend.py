"""Daily average severity for the trend chart."""
from datetime import datetime, time, timedelta

DAYS = 30


def window_start(today, tz):
    """Midnight at the start of the first day shown, in the patient's timezone."""
    return datetime.combine(today - timedelta(days=DAYS - 1), time.min, tzinfo=tz)


def summarise(logs, today, tz):
    """Average severity per day and overall for the last DAYS days.

    "days" has one item per day, oldest first.

    Days are calendar days where the patient is, not UTC days. A day with no
    entries has an average of None: missing data is not the same as zero.
    """
    by_day = {today - timedelta(days=n): [] for n in range(DAYS - 1, -1, -1)}
    for log in logs:
        moment = datetime.fromisoformat(log["logged_at"].replace("Z", "+00:00"))
        day = moment.astimezone(tz).date()
        if day in by_day:
            by_day[day].append(log["severity"])

    everything = [severity for values in by_day.values() for severity in values]
    return {
        "count": len(everything),
        "average_severity": average(everything),
        "days": [
            {"date": day.isoformat(), "count": len(v), "average_severity": average(v)}
            for day, v in by_day.items()
        ],
    }


def average(values):
    return round(sum(values) / len(values), 2) if values else None
