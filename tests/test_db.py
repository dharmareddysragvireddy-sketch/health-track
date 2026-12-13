import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from healthtrack import db

BASE = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


@pytest.fixture
def conn():
    connection = db.connect(":memory:")
    db.init_db(connection)
    yield connection
    connection.close()


def test_stores_and_retrieves_five_logs_with_unique_timestamps(conn):
    for day in range(5):
        db.add_log(conn, "p1", f"headache {day}", day + 1, BASE + timedelta(days=day))

    logs = db.get_logs(conn, "p1")

    assert len(logs) == 5
    assert len({log["logged_at"] for log in logs}) == 5


def test_logs_are_oldest_first_even_if_inserted_out_of_order(conn):
    for day in (3, 1, 2):
        db.add_log(conn, "p1", f"day {day}", 5, BASE + timedelta(days=day))

    assert [log["description"] for log in db.get_logs(conn, "p1")] == [
        "day 1", "day 2", "day 3",
    ]


def test_patients_only_see_their_own_logs(conn):
    db.add_log(conn, "p1", "cough", 3)
    db.add_log(conn, "p2", "nausea", 4)

    assert [log["description"] for log in db.get_logs(conn, "p1")] == ["cough"]


def test_timestamps_are_converted_to_utc(conn):
    ist = timezone(timedelta(hours=5, minutes=30))
    log = db.add_log(conn, "p1", "cough", 3, datetime(2026, 12, 1, 14, 30, tzinfo=ist))

    assert log["logged_at"] == "2026-12-01T09:00:00.000000Z"


def test_timestamp_without_timezone_is_rejected(conn):
    with pytest.raises(ValueError):
        db.add_log(conn, "p1", "cough", 3, datetime(2026, 12, 1, 9, 0))


@pytest.mark.parametrize(
    "patient_id, description, severity",
    [
        ("", "cough", 5),
        ("p1", "", 5),
        ("p1", "  \n\t ", 5),
        ("p1", None, 5),
        ("p1", "cough", 0),
        ("p1", "cough", 11),
        ("p1", "cough", 5.5),
        ("p1", "cough", "high"),
    ],
)
def test_database_rejects_invalid_rows(conn, patient_id, description, severity):
    with pytest.raises(sqlite3.IntegrityError):
        db.add_log(conn, patient_id, description, severity)

    assert conn.execute("SELECT COUNT(*) FROM symptom_logs").fetchone()[0] == 0
