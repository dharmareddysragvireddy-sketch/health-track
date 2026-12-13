# HealthTrack

Patients log symptoms and review them over time to share with their doctor.

## Setup

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m pytest

On macOS use `python3` to create the virtual environment.

## Run

    python -m flask --app healthtrack run --port 5001

Port 5001 is used because macOS AirPlay often occupies 5000.

## Using the web page

Open http://127.0.0.1:5001, enter a patient ID (for example `p001`) and press
Open. Entries are listed oldest first, so the newest is at the bottom.

To see the error handling, stop the server with Ctrl+C and press "Save entry".
The page explains the failure and keeps what you typed.

## Severity trend chart

The page shows the average severity per day for the last 30 days, using your
browser's timezone. Days with no entries are left as gaps.

To see it with sample data, run this once, then open patient `demo`:

    python seed_demo.py

The sample data is made up.

## API

`POST /api/patients/<patient_id>/logs` with a JSON body:

    {"description": "Headache", "severity": 6}

| Status | Meaning |
|---|---|
| 201 | Saved; returns a message and the stored log |
| 400 | Invalid patient ID, JSON, description or severity |
| 413 | Request larger than 16 KB |
| 415 | Content-Type is not `application/json` |
| 500 | Server error (no internal details are returned) |

`GET /api/patients/<patient_id>/logs` returns that patient's logs, oldest
first:

    {"patient_id": "p001", "count": 1, "logs": [{"id": 1, "patient_id": "p001",
     "description": "Headache", "severity": 6,
     "logged_at": "2026-12-13T11:39:44.877337Z"}]}

A patient with no entries gets an empty list. An invalid ID gets 400.

`GET /api/patients/<patient_id>/trend?tz=Asia/Kolkata` returns `count`,
`average_severity` and 30 `days`, each with `date`, `count` and
`average_severity` (`null` when there are no entries). `tz` defaults to UTC.

Rules: description is 1-1000 characters and not blank; severity is a whole
number from 1 to 10 (`"5"`, `5.5` and `true` are rejected); patient ID is
1-64 letters, digits, `-` or `_`. The server sets the timestamp.

## Key decisions

- **Plain HTML, CSS and JavaScript**: no build step; the page is small.
- **Validation on the server only**: one set of rules; the page shows its messages.
- **Chart drawn as SVG by hand**: no third-party script, so the content
  security policy can stay strict.
- **SQLite**: no server to install, enough for a single-instance demo.
- **UTC timestamps in one fixed text format**: text order equals time order.
- **CHECK constraints**: the database rejects bad data even if app code has a bug.

## Known limitation

There is no login. Anyone who knows a patient ID can act as that patient, so
this must not hold real patient data.

## AI usage

- Claude (Anthropic): wrote the first version of the data model, input validation,
  submit and list APIs, the web page and chart, sample data script, their tests and this README.
- What I verified or changed: _to be filled in by me_
