"""HealthTrack: patient symptom tracking."""
import os

from flask import Flask, g, jsonify
from werkzeug.exceptions import HTTPException

from . import db
from .api import bp


def create_app(database=None):
    """Build the Flask app. Tests pass their own database path."""
    app = Flask(__name__)
    app.config["DATABASE"] = database or os.environ.get(
        "HEALTHTRACK_DB", "healthtrack.db"
    )
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # refuse oversized requests

    conn = db.connect(app.config["DATABASE"])
    db.init_db(conn)
    conn.close()

    app.register_blueprint(bp)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.after_request
    def security_headers(response):
        # Only load scripts and styles from this app, and refuse to be framed.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.teardown_appcontext
    def close_connection(_error):
        conn = g.pop("conn", None)
        if conn is not None:
            conn.close()

    @app.errorhandler(HTTPException)
    def http_error(error):
        # JSON instead of Flask's default HTML error pages.
        return jsonify({"error": error.description}), error.code

    @app.errorhandler(Exception)
    def unexpected_error(error):
        # Log the details on the server; never send them to the client.
        app.logger.exception("Unhandled error")
        return jsonify({"error": "Something went wrong on the server."}), 500

    return app
