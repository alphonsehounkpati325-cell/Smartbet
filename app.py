from flask import Flask, request, redirect, session
import requests, sqlite3, random, numpy as np, joblib, threading, schedule, time, io, base64, os
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
import matplotlib.pyplot as plt

app = Flask(__name__)
app.secret_key = "smartbet_secure"

API_KEY = "TA_API_KEY"
HEADERS = {"x-apisports-key": API_KEY}

# ===== DATABASE =====
def init_db():
    conn = sqlite3.connect("smartbet.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT, password TEXT, is_vip INTEGER DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER, status TEXT)")
    conn.commit()
    conn.close()

init_db()

# ===== MATCHS =====
def get_matches():
    try:
        url = f"https://v3.football.api-sports.io/fixtures?next=10"
        res = requests.get(url, headers=HEADERS).json()
        return res.get("response", [])
    except:
        return []

# ===== IA SIMPLE =====
def engine():
    matches = get_matches()
    data = []

    for m in matches:
        home = m["teams"]["home"]["name"]
        away = m["teams"]["away"]["name"]

        conf = round(random.uniform(0.6, 0.9), 2)

        data.append({
            "match": f"{home} vs {away}",
            "confidence": conf
        })

    return data

# ===== AUTH =====
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        conn = sqlite3.connect("smartbet.db")
        conn.execute("INSERT INTO users(username,password) VALUES(?,?)",(u,p))
        conn.commit()
        conn.close()

        return redirect("/login")

    return "<form method=post><input name=username><input name=password><button>Register</button></form>"

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        conn = sqlite3.connect("smartbet.db")
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p)).fetchone()
        conn.close()

        if user:
            session["user_id"] = user[0]
            session["vip"] = user[3]
            return redirect("/dashboard")

    return "<form method=post><input name=username><input name=password><button>Login</button></form>"

# ===== DASHBOARD =====
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("vip") == 0:
        return "<h2>VIP requis</h2><a href='/pay'>Payer</a>"

    data = engine()

    html = "<h1>SMARTBET</h1>"

    for d in data:
        html += f"<p>{d['match']} - {d['confidence']*100:.0f}%</p>"

    return html

# ===== PAIEMENT (SIMULÉ) =====
@app.route("/pay")
def pay():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("smartbet.db")
    conn.execute("UPDATE users SET is_vip=1 WHERE id=?", (session["user_id"],))
    conn.execute("INSERT INTO payments(user_id,amount,status) VALUES (?,?,?)",(session["user_id"],2000,"SUCCESS"))
    conn.commit()
    conn.close()

    return "<h2>VIP ACTIVÉ</h2><a href='/dashboard'>Dashboard</a>"

# ===== ADMIN =====
@app.route("/admin")
def admin():
    conn = sqlite3.connect("smartbet.db")
    users = conn.execute("SELECT * FROM users").fetchall()
    payments = conn.execute("SELECT * FROM payments").fetchall()
    conn.close()

    total = sum([p[2] for p in payments])

    html = f"<h1>ADMIN</h1><h2>{total} FCFA</h2>"

    for u in users:
        html += f"<p>{u[1]} - {'VIP' if u[3]==1 else 'FREE'}</p>"

    return html

# ===== RUN =====
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
