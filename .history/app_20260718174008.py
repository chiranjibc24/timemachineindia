from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
import sqlite3


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "artifacts" / "members.db"
HOST = "127.0.0.1"
PORT = 5000


def init_db() -> None:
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


class AppHandler(SimpleHTTPRequestHandler):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, directory=str(BASE_DIR), **kwargs)

	def do_GET(self):
		parsed = urlparse(self.path)
		if parsed.path == "/":
			self.path = "/index.html"
			return super().do_GET()

		if parsed.path in {"/register", "/register.html"}:
			self.path = "/templates/register.html"
			return super().do_GET()

		return super().do_GET()

	def do_POST(self):
		parsed = urlparse(self.path)
		if parsed.path not in {"/register", "/register.html"}:
			self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
			return

		try:
			length = int(self.headers.get("Content-Length", "0"))
		except ValueError:
			length = 0

		body = self.rfile.read(length).decode("utf-8", errors="replace")
		form = parse_qs(body)

		full_name = form.get("full_name", [""])[0].strip()
		email = form.get("email", [""])[0].strip()
		phone = form.get("phone", [""])[0].strip()
		company = form.get("company", [""])[0].strip()

		if not full_name or not email:
			self._redirect_with_message("error", "Name and email are required")
			return

		try:
			with sqlite3.connect(DB_PATH) as conn:
				conn.execute(
					"""
					INSERT INTO members (full_name, email, phone, company)
					VALUES (?, ?, ?, ?)
					""",
					(full_name, email, phone, company),
				)
		except sqlite3.IntegrityError:
			self._redirect_with_message("error", "This email is already registered")
			return

		self._redirect_with_message("ok", "Registration successful")

	def _redirect_with_message(self, level: str, text: str) -> None:
		params = urlencode({"status": level, "message": text})
		self.send_response(HTTPStatus.SEE_OTHER)
		self.send_header("Location", f"/register.html?{params}")
		self.end_headers()


if __name__ == "__main__":
	init_db()
	server = ThreadingHTTPServer((HOST, PORT), AppHandler)
	print(f"Server running on http://{HOST}:{PORT}")
	try:
		server.serve_forever()
	except KeyboardInterrupt:
		print("\nServer stopped")
	finally:
		server.server_close()