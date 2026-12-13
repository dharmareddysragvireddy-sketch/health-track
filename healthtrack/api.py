"""HTTP routes for symptom logs."""
from flask import Blueprint, current_app, g, jsonify, request

from . import db
from .validation import is_valid_patient_id, validate_log

bp = Blueprint("api", __name__, url_prefix="/api")


def get_conn():
    """One database connection per request."""
    if "conn" not in g:
        g.conn = db.connect(current_app.config["DATABASE"])
    return g.conn


def error_response(message, status, details=None):
    body = {"error": message}
    if details:
        body["details"] = details
    return jsonify(body), status


@bp.post("/patients/<patient_id>/logs")
def create_log(patient_id):
    if not is_valid_patient_id(patient_id):
        return error_response(
            "Patient ID must be 1-64 letters, digits, hyphens or underscores.", 400
        )
    if not request.is_json:
        return error_response("Content-Type must be application/json.", 415)

    payload = request.get_json(silent=True)  # None if the JSON is malformed
    if not isinstance(payload, dict):
        return error_response("Request body must be a JSON object.", 400)

    data, errors = validate_log(payload)
    if errors:
        return error_response("Invalid input.", 400, errors)

    # The server sets the timestamp; any value sent by the client is ignored.
    log = db.add_log(get_conn(), patient_id, data["description"], data["severity"])
    return jsonify({"message": "Symptom log saved.", "log": log}), 201
