"""BookShelf - a small library manager (Flask + MySQL) for DevOps Assignment 3."""
import os
import time

import pymysql
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bookshelf-dev-secret")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "bookshelf"),
    "password": os.environ.get("DB_PASSWORD", "bookshelf"),
    "database": os.environ.get("DB_NAME", "bookshelf"),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}

GENRES = ["Fiction", "Non-Fiction", "Science", "Technology", "History", "Biography", "Other"]


def get_db():
    return pymysql.connect(**DB_CONFIG)


def init_db(retries=30, delay=2):
    """Wait for MySQL to accept connections, then create the schema."""
    for attempt in range(1, retries + 1):
        try:
            with get_db() as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS books (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        title VARCHAR(200) NOT NULL,
                        author VARCHAR(120) NOT NULL,
                        year INT NULL,
                        genre VARCHAR(40) NOT NULL DEFAULT 'Other',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            print("Database ready", flush=True)
            return
        except pymysql.MySQLError as exc:
            print(f"DB not ready (attempt {attempt}/{retries}): {exc}", flush=True)
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database")


def validate(form):
    errors = []
    title = form.get("title", "").strip()
    author = form.get("author", "").strip()
    year = form.get("year", "").strip()
    genre = form.get("genre", "Other")
    if not title:
        errors.append("Title is required.")
    if not author:
        errors.append("Author is required.")
    if year:
        if not year.isdigit() or not 1000 <= int(year) <= 2100:
            errors.append("Year must be a number between 1000 and 2100.")
    if genre not in GENRES:
        errors.append("Please choose a valid genre.")
    data = {"title": title, "author": author, "year": int(year) if year.isdigit() else None, "genre": genre}
    return data, errors


def fetch_book(book_id):
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM books WHERE id = %s", (book_id,))
        book = cur.fetchone()
    if not book:
        abort(404)
    return book


@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    with get_db() as conn, conn.cursor() as cur:
        if q:
            like = f"%{q}%"
            cur.execute(
                "SELECT * FROM books WHERE title LIKE %s OR author LIKE %s ORDER BY id DESC", (like, like)
            )
        else:
            cur.execute("SELECT * FROM books ORDER BY id DESC")
        books = cur.fetchall()
        cur.execute("SELECT COUNT(*) AS n FROM books")
        total = cur.fetchone()["n"]
    return render_template("index.html", books=books, q=q, total=total)


@app.route("/books/new", methods=["GET", "POST"])
def add_book():
    if request.method == "POST":
        data, errors = validate(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("form.html", book=data, genres=GENRES, mode="add"), 400
        with get_db() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO books (title, author, year, genre) VALUES (%s, %s, %s, %s)",
                (data["title"], data["author"], data["year"], data["genre"]),
            )
        flash(f'Book "{data["title"]}" added successfully.', "success")
        return redirect(url_for("index"))
    return render_template("form.html", book={}, genres=GENRES, mode="add")


@app.route("/books/<int:book_id>")
def view_book(book_id):
    return render_template("detail.html", book=fetch_book(book_id))


@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def edit_book(book_id):
    book = fetch_book(book_id)
    if request.method == "POST":
        data, errors = validate(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            data["id"] = book_id
            return render_template("form.html", book=data, genres=GENRES, mode="edit"), 400
        with get_db() as conn, conn.cursor() as cur:
            cur.execute(
                "UPDATE books SET title=%s, author=%s, year=%s, genre=%s WHERE id=%s",
                (data["title"], data["author"], data["year"], data["genre"], book_id),
            )
        flash(f'Book "{data["title"]}" updated successfully.', "success")
        return redirect(url_for("view_book", book_id=book_id))
    return render_template("form.html", book=book, genres=GENRES, mode="edit")


@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    book = fetch_book(book_id)
    with get_db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM books WHERE id = %s", (book_id,))
    flash(f'Book "{book["title"]}" deleted.', "success")
    return redirect(url_for("index"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/health")
def health():
    try:
        with get_db() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return jsonify(status="ok", database="up")
    except pymysql.MySQLError:
        return jsonify(status="error", database="down"), 503


@app.errorhandler(404)
def not_found(_e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
