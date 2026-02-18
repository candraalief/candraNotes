from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2
import os
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

def get_connection():
    return psycopg2.connect(app.config["DATABASE_URL"])

# ================= AUTH =================

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, password FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and check_password_hash(user[1], password):
            session["user_id"] = user[0]
            session["username"] = username
            return redirect("/dashboard")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO users (username, password) VALUES (%s,%s)",
                    (username, password))
        conn.commit()
        cur.close()
        conn.close()
        return redirect("/")

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ================= DASHBOARD =================

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM deadlines WHERE user_id=%s ORDER BY date",
                (session["user_id"],))
    deadlines = cur.fetchall()

    cur.execute("SELECT id,title FROM notes WHERE user_id=%s",
                (session["user_id"],))
    notes = cur.fetchall()

    cur.close()
    conn.close()

    return render_template("dashboard.html",
                           deadlines=deadlines,
                           notes=notes)


# ================= DEADLINE =================

@app.route("/deadline/add", methods=["POST"])
def add_deadline():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO deadlines (user_id,title,description,date,time)
        VALUES (%s,%s,%s,%s,%s)
    """, (
        session["user_id"],
        request.form["title"],
        request.form["description"],
        request.form["date"],
        request.form["time"]
    ))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/dashboard")


@app.route("/deadline/delete/<int:id>")
def delete_deadline(id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM deadlines WHERE id=%s AND user_id=%s",
                (id, session["user_id"]))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/dashboard")


# ================= NOTES =================

@app.route("/notes/create", methods=["POST"])
def create_note():
    title = request.form["title"]
    content = request.form["content"]
    password = generate_password_hash(request.form["password"])

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO notes (user_id,title,content,password)
        VALUES (%s,%s,%s,%s)
    """, (session["user_id"], title, content, password))

    conn.commit()
    cur.close()
    conn.close()

    return redirect("/dashboard")


@app.route("/notes/view/<int:id>", methods=["GET", "POST"])
def view_note(id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT title,content,password
        FROM notes
        WHERE id=%s AND user_id=%s
    """, (id, session["user_id"]))

    note = cur.fetchone()

    if request.method == "POST":
        if check_password_hash(note[2], request.form["password"]):
            cur.close()
            conn.close()
            return render_template("view_note.html",
                                   title=note[0],
                                   content=note[1])
        else:
            return "Password salah"

    cur.close()
    conn.close()

    return render_template("enter_password.html",
                           title=note[0])


if __name__ == "__main__":
    app.run(debug=True)
