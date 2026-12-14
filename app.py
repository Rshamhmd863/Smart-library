"""Smart Library backend: Flask + SQLite.

Run locally:   python app.py          (http://localhost:10000)
Production:    gunicorn app:app
"""
import os
import re
import secrets
import sqlite3
from datetime import datetime

from flask import Flask, g, jsonify, request, send_from_directory
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from seed import seed_books

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "smart_library.db"))
TOKEN_MAX_AGE = 7 * 24 * 3600  # 7 days

# Folder that holds home.html, login.html ... (served at the same address as the API)
_candidates = [os.environ.get("FRONTEND_DIR", ""), os.path.join(BASE_DIR, "static")]
FRONTEND_DIR = next((p for p in _candidates if p and os.path.exists(os.path.join(p, "home.html"))), None)


def _load_secret():
    secret = os.environ.get("SECRET_KEY")
    if secret:
        return secret
    path = os.path.join(os.path.dirname(DB_PATH), ".secret_key")
    if os.path.exists(path):
        return open(path).read().strip()
    secret = secrets.token_hex(32)
    with open(path, "w") as f:
        f.write(secret)
    return secret


app = Flask(__name__, static_folder=None)
serializer = URLSafeTimedSerializer(_load_secret(), salt="smart-library-auth")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ----------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        db.executescript(f.read())
    seed_books(db)
    db.close()


# ------------------------------------------------------------------ helpers
class ApiError(Exception):
    def __init__(self, message, status=400):
        self.message, self.status = message, status


@app.errorhandler(ApiError)
def handle_api_error(err):
    return jsonify(error=err.message), err.status


def user_json(row):
    return {"id": row["id"], "name": row["name"], "email": row["email"], "phone": row["phone"]}


def book_json(row):
    data = {k: row[k] for k in
            ("id", "title", "author", "category", "category_slug",
             "description", "color", "icon", "price", "pdf_url")}
    # Drop a file named <book id>.pdf into static/books/ and the reader finds it.
    if not data["pdf_url"] and FRONTEND_DIR and \
            os.path.exists(os.path.join(FRONTEND_DIR, "books", f"{row['id']}.pdf")):
        data["pdf_url"] = f"books/{row['id']}.pdf"
    return data


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Invalid request body.")
    return data


def current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ApiError("Please log in first.", 401)
    try:
        user_id = serializer.loads(header[7:], max_age=TOKEN_MAX_AGE)["uid"]
    except SignatureExpired:
        raise ApiError("Your session has expired. Please log in again.", 401)
    except (BadSignature, KeyError, TypeError):
        raise ApiError("Invalid session. Please log in again.", 401)
    row = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        raise ApiError("Account not found. Please log in again.", 401)
    return row


def make_token(user_id):
    return serializer.dumps({"uid": user_id})


def clean_user_fields(data, require_password=False):
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "") or "").strip()
    if not name or not email:
        raise ApiError("Please enter your name and email.")
    if len(name) > 100:
        raise ApiError("Name is too long.")
    if not EMAIL_RE.match(email):
        raise ApiError("Please enter a valid email address.")
    if len(phone) > 30:
        raise ApiError("Phone number is too long.")
    return name, email, phone


def get_book_or_404(book_id):
    row = get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if row is None:
        raise ApiError("Book not found.", 404)
    return row


def parse_book_id(data):
    try:
        return int(data.get("book_id"))
    except (TypeError, ValueError):
        raise ApiError("book_id is required.")


# --------------------------------------------------------------------- CORS
@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return resp


@app.route("/api/<path:_p>", methods=["OPTIONS"])
def preflight(_p):
    return "", 204


# --------------------------------------------------------------------- auth
@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.post("/api/auth/register")
def register():
    data = body()
    name, email, phone = clean_user_fields(data)
    password = str(data.get("password", ""))
    if len(password) < 8:
        raise ApiError("Password must contain at least 8 characters.")
    db = get_db()
    if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        raise ApiError("An account with this email already exists.", 409)
    cur = db.execute(
        "INSERT INTO users (name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
        (name, email, phone, generate_password_hash(password)),
    )
    db.commit()
    user = db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(token=make_token(user["id"]), user=user_json(user)), 201


@app.post("/api/auth/login")
def login():
    data = body()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        raise ApiError("Incorrect email or password.", 401)
    return jsonify(token=make_token(user["id"]), user=user_json(user))


# ------------------------------------------------------------------ account
@app.get("/api/me")
def me():
    return jsonify(user=user_json(current_user()))


@app.put("/api/me")
def update_me():
    user = current_user()
    name, email, phone = clean_user_fields(body())
    db = get_db()
    if db.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user["id"])).fetchone():
        raise ApiError("This email is already used by another account.", 409)
    db.execute("UPDATE users SET name = ?, email = ?, phone = ? WHERE id = ?",
               (name, email, phone, user["id"]))
    db.commit()
    row = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return jsonify(user=user_json(row))


# ------------------------------------------------------------------- books
@app.get("/api/books")
def list_books():
    slug = request.args.get("category", "").strip().lower()
    db = get_db()
    if slug:
        rows = db.execute("SELECT * FROM books WHERE category_slug = ? ORDER BY id", (slug,)).fetchall()
    else:
        rows = db.execute("SELECT * FROM books ORDER BY id").fetchall()
    return jsonify(books=[book_json(r) for r in rows])


@app.get("/api/books/<int:book_id>")
def one_book(book_id):
    return jsonify(book=book_json(get_book_or_404(book_id)))


# ---------------------------------------------------------------- my books
@app.get("/api/me/books")
def my_books():
    user = current_user()
    rows = get_db().execute(
        "SELECT b.* FROM books b JOIN user_books ub ON ub.book_id = b.id "
        "WHERE ub.user_id = ? ORDER BY ub.added_at DESC, b.id DESC", (user["id"],)).fetchall()
    return jsonify(books=[book_json(r) for r in rows])


@app.post("/api/me/books")
def add_my_book():
    user = current_user()
    book = get_book_or_404(parse_book_id(body()))
    db = get_db()
    exists = db.execute("SELECT 1 FROM user_books WHERE user_id = ? AND book_id = ?",
                        (user["id"], book["id"])).fetchone()
    if not exists:
        db.execute("INSERT INTO user_books (user_id, book_id) VALUES (?, ?)", (user["id"], book["id"]))
        if book["price"] > 0:  # saved payment record (no real payment processing)
            db.execute("INSERT INTO payments (user_id, book_id, title, amount, status) "
                       "VALUES (?, ?, ?, ?, 'completed')",
                       (user["id"], book["id"], f"Purchase: {book['title']}", book["price"]))
        db.commit()
    return jsonify(book=book_json(book)), (200 if exists else 201)


@app.delete("/api/me/books/<int:book_id>")
def remove_my_book(book_id):
    user = current_user()
    db = get_db()
    db.execute("DELETE FROM user_books WHERE user_id = ? AND book_id = ?", (user["id"], book_id))
    db.commit()
    return jsonify(ok=True)


# --------------------------------------------------------------- favorites
@app.get("/api/me/favorites")
def my_favorites():
    user = current_user()
    rows = get_db().execute(
        "SELECT b.* FROM books b JOIN favorites f ON f.book_id = b.id "
        "WHERE f.user_id = ? ORDER BY f.added_at DESC, b.id DESC", (user["id"],)).fetchall()
    return jsonify(books=[book_json(r) for r in rows])


@app.post("/api/me/favorites")
def add_favorite():
    user = current_user()
    book = get_book_or_404(parse_book_id(body()))
    db = get_db()
    db.execute("INSERT OR IGNORE INTO favorites (user_id, book_id) VALUES (?, ?)", (user["id"], book["id"]))
    db.commit()
    return jsonify(book=book_json(book))


@app.delete("/api/me/favorites/<int:book_id>")
def remove_favorite(book_id):
    user = current_user()
    db = get_db()
    db.execute("DELETE FROM favorites WHERE user_id = ? AND book_id = ?", (user["id"], book_id))
    db.commit()
    return jsonify(ok=True)


# ---------------------------------------------------------------- payments
@app.get("/api/me/payments")
def my_payments():
    user = current_user()
    rows = get_db().execute(
        "SELECT * FROM payments WHERE user_id = ? ORDER BY created_at DESC, id DESC",
        (user["id"],)).fetchall()
    out = []
    for r in rows:
        when = datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M:%S")
        out.append({"id": r["id"], "title": r["title"], "amount": r["amount"],
                    "status": r["status"], "date": when.strftime("%d %b %Y")})
    return jsonify(payments=out)


# ------------------------------------------------------- serve the frontend
@app.get("/")
def index():
    if not FRONTEND_DIR:
        return jsonify(message="Smart Library API is running.")
    return send_from_directory(FRONTEND_DIR, "home.html")


@app.get("/<path:filename>")
def static_files(filename):
    if filename.startswith("api/") or not FRONTEND_DIR:
        return jsonify(error="Not found."), 404
    return send_from_directory(FRONTEND_DIR, filename)


@app.errorhandler(404)
def not_found(_e):
    return jsonify(error="Not found."), 404


@app.errorhandler(405)
def bad_method(_e):
    return jsonify(error="Method not allowed."), 405


@app.errorhandler(500)
def server_error(_e):
    return jsonify(error="Something went wrong on the server."), 500


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)), debug=False)
