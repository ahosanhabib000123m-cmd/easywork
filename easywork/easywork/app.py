from flask import Flask, render_template, request, redirect, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "easyearn_secret")

# Admin login
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "1234")

DB_NAME = "data.db"

# DB connect
def db():
    return sqlite3.connect(DB_NAME)

# DB create
def init_db():
    conn = db()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id TEXT PRIMARY KEY,
        balance REAL DEFAULT 0
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        reward REAL NOT NULL
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS withdraws (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT NOT NULL,
        amount REAL NOT NULL,
        status TEXT DEFAULT 'pending'
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------- ROUTES ----------

@app.route("/")
def home():
    return redirect("/login")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("username")
        p = request.form.get("password")

        if u == ADMIN_USER and p == ADMIN_PASS:
            session["admin"] = True
            return redirect("/admin")

        return render_template("login.html", error="Wrong login")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    c = conn.cursor()

    c.execute("SELECT * FROM users")
    users = c.fetchall()

    c.execute("SELECT * FROM tasks")
    tasks = c.fetchall()

    c.execute("SELECT * FROM withdraws")
    withdraws = c.fetchall()

    conn.close()

    return render_template("admin.html", users=users, tasks=tasks, withdraws=withdraws)


@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    c = conn.cursor()

    if request.method == "POST":
        title = request.form.get("title")
        reward = request.form.get("reward")

        if title and reward:
            c.execute("INSERT INTO tasks (title, reward) VALUES (?, ?)", (title, float(reward)))
            conn.commit()

    c.execute("SELECT * FROM tasks")
    data = c.fetchall()

    conn.close()
    return render_template("tasks.html", tasks=data)


@app.route("/approve/<int:id>")
def approve(id):
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    c = conn.cursor()
    c.execute("UPDATE withdraws SET status='approved' WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin")


@app.route("/reject/<int:id>")
def reject(id):
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    c = conn.cursor()
    c.execute("UPDATE withdraws SET status='rejected' WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin")


# ---------- RUN (RENDER FIX) ----------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)