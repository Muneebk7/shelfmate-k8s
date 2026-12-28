"""ShelfMate: a personal reading list backed by PostgreSQL."""
import os
import re
import secrets
import time
from functools import wraps
from pathlib import Path

import psycopg
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash, generate_password_hash

STATUSES = ["To Read", "Reading", "Finished"]
# Seconds the home page waits before responding; baked into the image at build time.
RESPONSE_DELAY = float(Path(__file__).with_name("RESPONSE_DELAY").read_text().strip())

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]


def db():
    if "db" not in g:
        g.db = psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, autocommit=True)
    return g.db


@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    with app.open_resource("schema.sql") as f:
        db().execute(f.read())


@app.before_request
def check_csrf():
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400)


@app.context_processor
def inject_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return {"csrf": session["csrf"], "statuses": STATUSES}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    time.sleep(RESPONSE_DELAY)
    return redirect(url_for("books" if "user_id" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    if request.method == "POST":
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("All fields are required.", "error")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            flash("Enter a valid email address.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            try:
                db().execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    (name, email, generate_password_hash(password)),
                )
            except psycopg.errors.UniqueViolation:
                flash("That email is already registered.", "error")
            else:
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
    return render_template("register.html", name=name, email=email)


@app.route("/login", methods=["GET", "POST"])
def login():
    email = request.form.get("email", "").strip().lower()
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE email = %s", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            return redirect(url_for("books"))
        flash("Invalid email or password.", "error")
    return render_template("login.html", email=email)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/books")
@login_required
def books():
    query = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    sql = "SELECT * FROM books WHERE user_id = %s"
    params = [session["user_id"]]
    if query:
        sql += " AND (title ILIKE %s OR author ILIKE %s)"
        like = "%" + re.sub(r"([\\%_])", r"\\\1", query) + "%"
        params += [like, like]
    if status in STATUSES:
        sql += " AND status = %s"
        params.append(status)
    rows = db().execute(sql + " ORDER BY id DESC", params).fetchall()
    return render_template("books.html", books=rows, q=query, status=status)


def book_from_form():
    book = {key: request.form.get(key, "").strip() for key in ("title", "author", "status")}
    if not book["title"] or not book["author"]:
        flash("Title and author are required.", "error")
        return book, False
    if book["status"] not in STATUSES:
        abort(400)
    return book, True


def own_book(book_id):
    book = db().execute(
        "SELECT * FROM books WHERE id = %s AND user_id = %s", (book_id, session["user_id"])
    ).fetchone()
    return book or abort(404)


@app.route("/books/new", methods=["GET", "POST"])
@login_required
def new_book():
    book = {"title": "", "author": "", "status": STATUSES[0]}
    if request.method == "POST":
        book, ok = book_from_form()
        if ok:
            db().execute(
                "INSERT INTO books (user_id, title, author, status) VALUES (%s, %s, %s, %s)",
                (session["user_id"], book["title"], book["author"], book["status"]),
            )
            flash("Book added.", "success")
            return redirect(url_for("books"))
    return render_template("book_form.html", book=book, heading="Add a book")


@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit_book(book_id):
    book = own_book(book_id)
    if request.method == "POST":
        book, ok = book_from_form()
        if ok:
            db().execute(
                "UPDATE books SET title = %s, author = %s, status = %s WHERE id = %s AND user_id = %s",
                (book["title"], book["author"], book["status"], book_id, session["user_id"]),
            )
            flash("Book updated.", "success")
            return redirect(url_for("books"))
    return render_template("book_form.html", book=book, heading="Edit book")


@app.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book(book_id):
    own_book(book_id)
    db().execute("DELETE FROM books WHERE id = %s AND user_id = %s", (book_id, session["user_id"]))
    flash("Book deleted.", "success")
    return redirect(url_for("books"))


@app.route("/health")
def health():
    db().execute("SELECT 1")
    return "ok"
