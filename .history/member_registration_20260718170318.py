from pathlib import Path
import sqlite3

from flask import Flask, render_template, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "artifacts" / "members.db"

app = Flask(__name__)


def init_db() -> None:
    """Create the members table if it does not exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT,
                company TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


@app.route("/")
def home():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/images/<path:filename>")
def images(filename: str):
    return send_from_directory(BASE_DIR / "images", filename)


@app.route("/register", methods=["GET", "POST"])
@app.route("/register.html", methods=["GET", "POST"])
def register():
    message = ""
    success = False
    form_data = {
        "full_name": "",
        "email": "",
        "phone": "",
        "company": "",
    }

    if request.method == "POST":
        form_data = {
            "full_name": request.form.get("full_name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "phone": request.form.get("phone", "").strip(),
            "company": request.form.get("company", "").strip(),
        }

        if not form_data["full_name"] or not form_data["email"]:
            message = "Name and email are required."
        else:
            try:
                with sqlite3.connect(DB_PATH) as conn:
                    conn.execute(
                        """
                        INSERT INTO members (full_name, email, phone, company)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            form_data["full_name"],
                            form_data["email"],
                            form_data["phone"],
                            form_data["company"],
                        ),
                    )
                message = "Registration successful. Welcome to Time Machine India!"
                success = True
                form_data = {
                    "full_name": "",
                    "email": "",
                    "phone": "",
                    "company": "",
                }
            except sqlite3.IntegrityError:
                message = "This email is already registered."

    return render_template("register.html", message=message, success=success, form_data=form_data)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
