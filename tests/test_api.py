import pytest

from healthtrack import create_app, db

URL = "/api/patients/p001/logs"


@pytest.fixture
def app(tmp_path):
    return create_app(str(tmp_path / "test.db"))


@pytest.fixture
def client(app):
    return app.test_client()


def stored_logs(app):
    conn = db.connect(app.config["DATABASE"])
    logs = db.get_logs(conn, "p001")
    conn.close()
    return logs


def test_valid_entry_is_saved(app, client):
    response = client.post(URL, json={"description": "  Headache  ", "severity": 6})

    assert response.status_code == 201
    assert response.json["message"] == "Symptom log saved."
    assert response.json["log"]["description"] == "Headache"
    assert stored_logs(app) == [response.json["log"]]


@pytest.mark.parametrize("severity", [1, 10])
def test_severity_limits_are_accepted(client, severity):
    response = client.post(URL, json={"description": "Cough", "severity": severity})

    assert response.status_code == 201


@pytest.mark.parametrize("severity", [0, 11, -1, 5.5, 5.0, "5", True, None])
def test_bad_severity_is_rejected(app, client, severity):
    response = client.post(URL, json={"description": "Cough", "severity": severity})

    assert response.status_code == 400
    assert "severity" in response.json["details"]
    assert stored_logs(app) == []


@pytest.mark.parametrize(
    "description",
    ["", "   ", "\n\t", "​", "\x00abc", "\ud800", None, 123, "x" * 1001],
)
def test_bad_description_is_rejected(app, client, description):
    response = client.post(URL, json={"description": description, "severity": 5})

    assert response.status_code == 400
    assert "description" in response.json["details"]
    assert stored_logs(app) == []


def test_missing_fields_are_all_reported(client):
    response = client.post(URL, json={})

    assert set(response.json["details"]) == {"description", "severity"}


@pytest.mark.parametrize("body", ["not json", "[1, 2]", '"text"', ""])
def test_body_must_be_a_json_object(client, body):
    response = client.post(URL, data=body, content_type="application/json")

    assert response.status_code == 400
    assert "error" in response.json


def test_wrong_content_type_is_rejected(client):
    response = client.post(URL, data="description=Cough&severity=3")

    assert response.status_code == 415


def test_oversized_request_is_rejected(client):
    response = client.post(URL, json={"description": "x" * 20000, "severity": 5})

    assert response.status_code == 413
    assert "error" in response.json


@pytest.mark.parametrize("patient_id", ["a b", "x" * 65, "p1;drop"])
def test_bad_patient_id_is_rejected(client, patient_id):
    response = client.post(
        f"/api/patients/{patient_id}/logs",
        json={"description": "Cough", "severity": 3},
    )

    assert response.status_code == 400


def test_client_cannot_set_the_timestamp(client):
    response = client.post(
        URL,
        json={"description": "Cough", "severity": 3, "logged_at": "1999-01-01"},
    )

    assert not response.json["log"]["logged_at"].startswith("1999")


def test_server_errors_do_not_leak_details(client, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(db, "add_log", broken)
    response = client.post(URL, json={"description": "Cough", "severity": 3})

    assert response.status_code == 500
    assert "secret" not in response.get_data(as_text=True)
