#!/usr/bin/env python3
"""Password Generator — web UI (Flask).

Thin routes only: each handler parses and validates its HTTP input,
calls one service function from :mod:`main`, then renders a page or
redirects. All rules (length/count limits, character pool, password
generation) live in ``main.py``; nothing about passwords is decided
here.

Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 main.py --help
"""

from __future__ import annotations

import os
import sys

from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import main as cli

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Password Generator"
APP_TAGLINE = "Secure random passwords with customizable length and characters"

DEFAULTS = {
    "length": 16,
    "count": 1,
    "uppercase": True,
    "lowercase": True,
    "digits": True,
    "symbols": True,
    "exclude_ambiguous": False,
}

# Character toggles default to False on the form (an unchecked checkbox
# is absent from the POST), but to True for the JSON/GET API.
FORM_DEFAULTS = {**DEFAULTS, "uppercase": False, "lowercase": False,
                 "digits": False, "symbols": False}


def _parse_int(raw: object, default: int) -> int | None:
    """Parse a whole number from a form/JSON value; ``None`` if invalid."""
    if raw is None or raw == "":
        return default
    try:
        return int(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _parse_bool(raw: object, default: bool) -> bool:
    """Parse a boolean from a form/JSON value; ``default`` when absent."""
    if raw is None:
        return default
    if isinstance(raw, bool):
        return raw
    return str(raw).lower() in ("1", "true", "on", "yes")


def parse_options(values: dict, defaults: dict | None = None) -> dict:
    """Read length/count/character options from a form or JSON dict.

    Raises :class:`cli.PasswordError` when a value is not a whole
    number or is outside the service limits.
    """
    defaults = DEFAULTS if defaults is None else defaults
    length = _parse_int(values.get("length"), defaults["length"])
    count = _parse_int(values.get("count"), defaults["count"])
    if length is None or count is None:
        raise cli.PasswordError("Length and count must be whole numbers.")
    if length < cli.MIN_LENGTH or length > cli.MAX_LENGTH:
        raise cli.PasswordError(
            f"Length must be between {cli.MIN_LENGTH} and {cli.MAX_LENGTH}.")
    if count < cli.MIN_COUNT or count > cli.MAX_COUNT:
        raise cli.PasswordError(
            f"Count must be between {cli.MIN_COUNT} and {cli.MAX_COUNT}.")
    return {
        "length": length,
        "count": count,
        "uppercase": _parse_bool(values.get("uppercase"),
                                 defaults["uppercase"]),
        "lowercase": _parse_bool(values.get("lowercase"),
                                 defaults["lowercase"]),
        "digits": _parse_bool(values.get("digits"), defaults["digits"]),
        "symbols": _parse_bool(values.get("symbols"), defaults["symbols"]),
        "exclude_ambiguous": _parse_bool(
            values.get("exclude_ambiguous"), defaults["exclude_ambiguous"]),
    }


def generate(options: dict) -> list[str]:
    """Generate passwords for ``options`` via the service layer."""
    return cli.generate_passwords(
        options["length"], options["count"],
        uppercase=options["uppercase"], lowercase=options["lowercase"],
        digits=options["digits"], symbols=options["symbols"],
        exclude_ambiguous=options["exclude_ambiguous"])


def pool_for(options: dict) -> str:
    """Return the character pool for ``options`` via the service layer."""
    return cli.build_charset(
        options["uppercase"], options["lowercase"], options["digits"],
        options["symbols"], options["exclude_ambiguous"])


def current_options() -> dict:
    """Return the options for the form: the last generation, or defaults."""
    saved = session.get("last_options") or {}
    options = dict(DEFAULTS)
    options.update({k: v for k, v in saved.items() if k in options})
    return options


@app.context_processor
def inject_globals() -> dict:
    """Make the app name and tagline available to every template."""
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index() -> str:
    """Dashboard: stat cards, the generate form and the last passwords."""
    options = current_options()
    try:
        pool_size = len(pool_for(options))
    except cli.PasswordError:
        pool_size = 0
    passwords = session.get("last_passwords")
    stats = {
        "pool_size": pool_size,
        "length": options["length"],
        "count": options["count"],
        "types": cli.character_type_count(
            options["uppercase"], options["lowercase"], options["digits"],
            options["symbols"]),
    }
    return render_template("index.html", options=options, pool_size=pool_size,
                           passwords=passwords, stats=stats)


@app.route("/generate", methods=["POST"])
def generate_form() -> str:
    """Generate passwords from the dashboard form, then go back."""
    try:
        options = parse_options(dict(request.form), FORM_DEFAULTS)
        passwords = generate(options)
    except cli.PasswordError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    session["last_options"] = options
    session["last_passwords"] = passwords
    flash(f"Generated {len(passwords)} password(s).", "success")
    return redirect(url_for("index"))


def _api_payload(values: dict) -> tuple[dict, int]:
    """Build the JSON payload for a generated set, or an error payload."""
    try:
        options = parse_options(values)
        passwords = generate(options)
    except cli.PasswordError as exc:
        return {"error": str(exc)}, 400
    return {"passwords": passwords, "length": options["length"],
            "count": options["count"],
            "pool_size": len(pool_for(options))}, 200


@app.route("/api/generate")
def api_generate() -> tuple[Response, int]:
    """Generate passwords from query parameters (live regeneration)."""
    payload, status = _api_payload(request.args.to_dict())
    return jsonify(payload), status


@app.route("/api/generate", methods=["POST"])
def api_generate_post() -> tuple[Response, int]:
    """Generate passwords from a JSON body (live regeneration)."""
    payload, status = _api_payload(request.get_json(silent=True) or {})
    return jsonify(payload), status


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
