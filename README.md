# HealthTrack

A web app where patients log symptoms, review them over time and show the
history to their doctor. HealthTrack is a fictional startup; all sample data is
made up.

Built with Python (Flask), SQLite and plain HTML, CSS and JavaScript.

## Setup and run

Needs Python 3.9 or newer and Git.

    git clone https://github.com/dharmareddysragvireddy-sketch/health-track.git
    cd health-track
    python3 -m venv .venv
    source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
    python -m pip install -r requirements.txt
    python seed_demo.py              # optional sample data for patient "demo"
    python -m flask --app healthtrack run --port 5001

Open http://127.0.0.1:5001, enter a patient ID (`demo`, or a new one such as
`p001`) and press Open. Port 5001 is used because macOS AirPlay often takes 5000.

The database is the file `healthtrack.db`. Set `HEALTHTRACK_DB` to use another
path.

## Tests

    python -m pytest

The tests cover the database, the API and the trend calculation. The page's
JavaScript has no automated tests in this repository.

## Requirements and where to find them

| Requirement | Code | Tests |
|---|---|---|
| Data model: patient ID, description, severity, timestamp | `healthtrack/db.py` | `tests/test_db.py` |
| Submit endpoint with validation | `healthtrack/api.py`, `validation.py` | `tests/test_api.py` |
| A patient's logs, oldest first | `healthtrack/api.py`, `db.py` | `tests/test_api.py` |
| Form and table, newest at the bottom | `healthtrack/static/` | checked by hand |
| Error messages when saving fails | `healthtrack/static/app.js` | checked by hand |
| 30-day average severity chart | `healthtrack/trend.py`, `static/chart.js` | `tests/test_trend.py` |

## API

| Method and path | Purpose |
|---|---|
| `POST /api/patients/<patient_id>/logs` | Save an entry |
| `GET /api/patients/<patient_id>/logs` | All entries, oldest first |
| `GET /api/patients/<patient_id>/trend?tz=Asia/Kolkata` | Daily averages for 30 days |

Save an entry:

    curl -i -X POST http://127.0.0.1:5001/api/patients/p001/logs \\
      -H "Content-Type: application/json" \\
      -d '{"description":"Headache","severity":6}'

Rules: description is 1-1000 characters and not blank; severity is a whole
number from 1 to 10 (`"5"`, `5.5` and `true` are rejected); patient ID is
1-64 letters, digits, `-` or `_`. The server sets the timestamp.

| Status | Meaning |
|---|---|
| 200 | Data returned (an unknown patient has an empty list) |
| 201 | Entry saved |
| 400 | Invalid patient ID, JSON, description, severity or timezone |
| 413 | Request larger than 16 KB |
| 415 | Content-Type is not `application/json` |
| 500 | Server error; no internal details are returned |

## Key decisions

- **SQLite**: a real database with no server to install.
- **Rules checked twice**: `validation.py` gives readable messages, and database
  `CHECK` constraints reject bad rows even if the code has a bug.
- **Field rules live on the server**: the page shows the server's
  messages, so the rules are not repeated in JavaScript.
- **UTC timestamps in one fixed format**: sorting the text sorts by time.
- **One request function in the page**: all failures are handled in one place.
  If the connection drops, the page says it cannot confirm the save, which
  helps avoid duplicate entries. Typed text is kept.
- **Days without entries are gaps in the chart**, not zero, which would look
  like "no symptoms".
- **Days follow the viewer's timezone**, not UTC.
- **Chart drawn as SVG by hand**: no third-party script.

## Security

- SQL uses `?` placeholders, which prevents SQL injection.
- The page inserts text with `textContent`, so typed HTML does not run.
- A Content Security Policy allows only this app's own scripts and styles.
- API replies are marked `Cache-Control: no-store`.
- Request size is limited and error details stay on the server.

## Limitations

- **No login.** Anyone who knows a patient ID can read and add entries, so this
  must not hold real patient data. Authentication would come first.
- Doctors see the history on the patient's screen; they have no own account.
- Entries cannot be edited or deleted.
- The table shows all entries, without paging.
- Flask's development server is for local use only.

## AI Usage

**Tool:** Claude (Anthropic), used as a development assistant.

**How I used it:**

- Used Claude to clarify technical concepts, understand errors, and troubleshoot
  issues encountered during development.
- Took assistance with debugging, identifying possible solutions, and improving
  the application.
- Used it for guidance on project structure, implementation approaches, testing,
  and Git/GitHub workflows.
- Discussed design decisions and explored ways to make the application more
  reliable and user-friendly.

**My involvement and verification:**

I was actively involved throughout the development process, making
implementation decisions, reviewing the suggested solutions, and verifying
the application's functionality.

On my Mac, I independently:

- Ran the complete test suite.
- Tested valid and invalid API requests using `curl`.
- Verified that entries appeared correctly in the browser.
- Tested error handling by stopping and restarting the server.
- Checked the chart using my own entries and sample data.

Claude was used as a supporting tool for problem-solving and guidance, while I
reviewed and verified the final application.
