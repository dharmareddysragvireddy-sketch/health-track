"""Data model and storage for patient symptom logs (SQLite)."""
import sqlite3
from datetime import datetime, timezone

# The CHECK constraints are a safety net: even if a caller skips
# validation, the database refuses bad rows.
SCHEMA = """
CREATE TABLE IF NOT EXISTS symptom_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id  TEXT    NOT NULL
                CHECK (length(trim(patient_id, ' ' || char(9, 10, 13))) > 0),
    description TEXT    NOT NULL
                CHECK (length(trim(description, ' ' || char(9, 10, 13))) > 0),
    severity    INTEGER NOT NULL
                CHECK (typeof(severity) = 'integer' AND severity BETWEEN 1 AND 10),
    logged_at   TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_logs_patient_time
    ON symptom_logs (patient_id, logged_at);
"""


def connect(path):
    """Open a connection whose rows can be read by column name."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn):
    """Create the table and index. Safe to run more than once."""
    conn.executescript(SCHEMA)


def format_timestamp(moment):
    """Convert an aware datetime to fixed-width UTC text.

    Every value has the same shape, so sorting the text also sorts by time.
    """
    if moment.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    utc = moment.astimezone(timezone.utc)
    return utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def add_log(conn, patient_id, description, severity, logged_at=None):
    """Store one symptom log and return it as a dict.

    logged_at defaults to now. Passing it explicitly is for tests and demo data.
    """
    timestamp = format_timestamp(logged_at or datetime.now(timezone.utc))
    with conn:  # commits on success, rolls back on error
        cursor = conn.execute(
            # "?" placeholders keep user input out of the SQL text.
            "INSERT INTO symptom_logs (patient_id, description, severity, logged_at) "
            "VALUES (?, ?, ?, ?)",
            (patient_id, description, severity, timestamp),
        )
    row = conn.execute(
        "SELECT * FROM symptom_logs WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return dict(row)


def get_logs(conn, patient_id, since=None):
    """Return one patient's logs, oldest first, optionally from a given time."""
    start = format_timestamp(since) if since else ""  # "" sorts before any time
    rows = conn.execute(
        "SELECT * FROM symptom_logs WHERE patient_id = ? AND logged_at >= ? "
        "ORDER BY logged_at ASC, id ASC",
        (patient_id, start),
    ).fetchall()
    return [dict(row) for row in rows]
