"""Add MADE-UP sample data for the patient "demo", to show the trend chart."""
import os
import random
from datetime import datetime, timedelta, timezone

from healthtrack import db

SYMPTOMS = ["Headache", "Fatigue", "Nausea", "Cough", "Dizziness", "Back pain"]


def seed(conn, now):
    """Insert about a month of entries. Does nothing if "demo" already has data."""
    if db.get_logs(conn, "demo"):
        return 0
    random.seed(7)  # same data every run
    added = 0
    for days_ago in range(29, -1, -1):
        if days_ago in (9, 20, 21):  # a few empty days, to show gaps
            continue
        typical = 3 + days_ago // 6  # slowly improving
        for number in range(random.randint(1, 2)):
            db.add_log(
                conn,
                "demo",
                random.choice(SYMPTOMS),
                max(1, min(10, typical + random.randint(-1, 1))),
                now - timedelta(days=days_ago, minutes=1 + 37 * number),
            )
            added += 1
    return added


if __name__ == "__main__":
    connection = db.connect(os.environ.get("HEALTHTRACK_DB", "healthtrack.db"))
    db.init_db(connection)
    count = seed(connection, datetime.now(timezone.utc))
    connection.close()
    print(f"Added {count} sample entries." if count else "Sample data already exists.")
