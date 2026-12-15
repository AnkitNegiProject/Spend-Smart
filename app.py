import os
from flask import Flask, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
from datetime import datetime

app = Flask(__name__)
app.secret_key = "clean_slate_expense_key"
init_db()

@app.route("/")
def home():
    if 'user_id' in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        pwd = generate_password_hash(request.form.get("password"))
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (email, password) VALUES (%s, %s)", (email, pwd))
            conn.commit()
            flash("Account created! Please login.")
            return redirect(url_for("login"))
        except:
            conn.rollback()
            flash("Email already exists.")
        finally:
            cur.close()
            conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        pwd = request.form.get("password")
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        if user and check_password_hash(user['password'], pwd):
            session['user_id'] = user['id']
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.")
    return render_template("login.html")

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for("login"))
    
    uid = session['user_id']
    conn = get_db()
    cur = conn.cursor()

    if request.method == "POST":
        title = request.form.get("title")
        amount = request.form.get("amount")
        if title and amount:
            cur.execute(
                "INSERT INTO expenses (user_id, title, amount, date) VALUES (%s, %s, %s, %s)",
                (uid, title, float(amount), datetime.now().strftime('%Y-%m-%d'))
            )
            conn.commit()
            flash("Expense added successfully!")
            return redirect(url_for("dashboard"))

    # Fetch user expenses
    cur.execute("SELECT * FROM expenses WHERE user_id = %s ORDER BY id DESC", (uid,))
    expenses = cur.fetchall()

    # Calculate total spent
    cur.execute("SELECT SUM(amount) FROM expenses WHERE user_id = %s", (uid,))
    total_res = cur.fetchone()
    total_spent = total_res[0] if total_res and total_res[0] else 0.0

    cur.close()
    conn.close()

    return render_template("dashboard.html", expenses=expenses, total_spent=total_spent)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)
