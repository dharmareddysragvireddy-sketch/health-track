# HealthTrack

Patients log symptoms and review them over time to share with their doctor.

## Setup

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m pytest

## Key decisions

- **SQLite**: no server to install, enough for a single-instance demo.
- **UTC timestamps in one fixed text format**: text order equals time order.
- **CHECK constraints**: the database rejects bad data even if app code has a bug.

## AI usage

- Claude (Anthropic): wrote the first version of the data model and its tests.
- What I verified or changed: _to be filled in by me_
