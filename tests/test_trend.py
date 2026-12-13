from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from healthtrack import create_app, db, trend
from seed_demo import seed

TODAY = date(2026, 12, 13)
UTC = timezone.utc


def log(severity, logged_at):
    return {"severity": severity, "logged_at": logged_at}


def by_date(summary):
    return {day["date"]: day for day in summary["days"]}


def test_covers_thirty_days_ending_today():
    days = trend.summarise([], TODAY, UTC)["days"]

    assert len(days) == 30
    assert (days[0]["date"], days[-1]["date"]) == ("2026-11-14", "2026-12-13")


def test_averages_each_day_and_leaves_empty_days_as_none():
    logs = [log(2, "2026-12-12T08:00:00Z"), log(5, "2026-12-12T20:00:00Z"),
            log(8, "2026-12-13T08:00:00Z")]

    summary = trend.summarise(logs, TODAY, UTC)
    days = by_date(summary)

    assert days["2026-12-12"]["average_severity"] == 3.5
    assert days["2026-12-13"]["average_severity"] == 8
    assert days["2026-12-11"]["average_severity"] is None
    assert (summary["count"], summary["average_severity"]) == (3, 5)


def test_entries_older_than_the_window_are_ignored():
    summary = trend.summarise([log(9, "2026-11-13T23:59:00Z")], TODAY, UTC)

    assert summary["count"] == 0
    assert summary["average_severity"] is None


def test_day_is_the_patients_local_day():
    # 20:00 UTC is already the next morning in India.
    logs = [log(4, "2026-12-01T20:00:00Z")]

    days = by_date(trend.summarise(logs, TODAY, ZoneInfo("Asia/Kolkata")))

    assert days["2026-12-02"]["count"] == 1
    assert days["2026-12-01"]["count"] == 0


@pytest.fixture
def client(tmp_path):
    return create_app(str(tmp_path / "test.db")).test_client()


def test_trend_endpoint_uses_saved_entries(client):
    for severity in (4, 7):
        client.post("/api/patients/p001/logs",
                    json={"description": "Cough", "severity": severity})

    response = client.get("/api/patients/p001/trend?tz=Asia/Kolkata")

    assert response.status_code == 200
    assert response.json["count"] == 2
    assert response.json["average_severity"] == 5.5


@pytest.mark.parametrize("name", ["Mars/Base", "", "../etc/passwd", "/etc/passwd", "x" * 500])
def test_trend_rejects_unknown_timezones(client, name):
    response = client.get("/api/patients/p001/trend", query_string={"tz": name})

    assert response.status_code == 400


def test_sample_data_is_added_only_once():
    conn = db.connect(":memory:")
    db.init_db(conn)
    now = datetime(2026, 12, 13, 12, tzinfo=UTC)

    assert seed(conn, now) >= 27
    assert seed(conn, now) == 0
    assert all(entry["logged_at"] <= db.format_timestamp(now)
               for entry in db.get_logs(conn, "demo"))
    conn.close()
