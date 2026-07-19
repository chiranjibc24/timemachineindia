from __future__ import annotations

import sqlite3
from pathlib import Path
from urllib.parse import quote_plus

from flask import Flask, redirect, request, send_from_directory
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "users.db"

app = Flask(__name__)


def init_db() -> None:
    """Create the users table if it does not already exist."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


@app.get("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.post("/register")
def register():
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    password = request.form.get("password") or ""
    confirm_password = request.form.get("confirm_password") or ""
    agree_terms = request.form.get("agree_terms")

    if not full_name or not email or not phone or not password:
        return _redirect_with_feedback("error", "Please fill in all required fields.")

    if password != confirm_password:
        return _redirect_with_feedback("error", "Passwords do not match.")

    if len(password) < 8:
        return _redirect_with_feedback("error", "Password must be at least 8 characters.")

    if agree_terms != "yes":
        return _redirect_with_feedback("error", "Please accept the terms to continue.")

    password_hash = generate_password_hash(password)

    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO users (full_name, email, phone, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (full_name, email, phone, password_hash),
            )
            conn.commit()
    except sqlite3.IntegrityError:
        return _redirect_with_feedback("error", "This email is already registered.")

    return _redirect_with_feedback("success", "Registration successful. You can now log in.")


@app.get("/<path:asset_path>")
def static_assets(asset_path: str):
    return send_from_directory(BASE_DIR, asset_path)


def _redirect_with_feedback(status: str, message: str):
    encoded_message = quote_plus(message)
    return redirect(f"/?reg={status}&msg={encoded_message}#register")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
