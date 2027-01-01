"""Assignment Submission Portal — Flask app."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = "devops-labmid-csc418"

# Simple pattern: must look like http(s)://host/...
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)


def get_data_dir() -> Path:
    """Read DATA_DIR on every call so tests can point storage at a temp folder."""
    default = Path(__file__).resolve().parent / "data"
    return Path(os.environ.get("DATA_DIR", str(default)))


def get_data_file() -> Path:
    return get_data_dir() / "submissions.json"


def load_submissions() -> list[dict]:
    data_file = get_data_file()
    if not data_file.exists():
        return []
    try:
        return json.loads(data_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def save_submissions(items: list[dict]) -> None:
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    get_data_file().write_text(json.dumps(items, indent=2), encoding="utf-8")


def validate_submission(name: str, reg_no: str, title: str, url: str) -> list[str]:
    """Return a list of validation error messages (empty if valid)."""
    errors: list[str] = []
    if not name or not name.strip():
        errors.append("Name is required.")
    if not reg_no or not reg_no.strip():
        errors.append("Registration number is required.")
    if not title or not title.strip():
        errors.append("Assignment title is required.")
    if not url or not url.strip():
        errors.append("Submission URL is required.")
    else:
        cleaned = url.strip()
        if not URL_RE.match(cleaned):
            errors.append("Submission URL is invalid. Use a full http:// or https:// link.")
        else:
            parsed = urlparse(cleaned)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                errors.append("Submission URL is invalid. Use a full http:// or https:// link.")
    return errors


def add_submission(name: str, reg_no: str, title: str, url: str) -> tuple[bool, list[str], dict | None]:
    """Validate and save. Returns (ok, errors, saved_item_or_None)."""
    errors = validate_submission(name, reg_no, title, url)
    if errors:
        return False, errors, None
    item = {
        "name": name.strip(),
        "reg_no": reg_no.strip(),
        "title": title.strip(),
        "url": url.strip(),
    }
    items = load_submissions()
    items.append(item)
    save_submissions(items)
    return True, [], item


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name", "")
        reg_no = request.form.get("reg_no", "")
        title = request.form.get("title", "")
        url = request.form.get("url", "")
        ok, errors, _ = add_submission(name, reg_no, title, url)
        if ok:
            flash("Submission saved successfully.", "success")
            return redirect(url_for("index"))
        for err in errors:
            flash(err, "error")
        return render_template(
            "index.html",
            submissions=load_submissions(),
            form={"name": name, "reg_no": reg_no, "title": title, "url": url},
        )

    return render_template(
        "index.html",
        submissions=load_submissions(),
        form={"name": "", "reg_no": "", "title": "", "url": ""},
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
