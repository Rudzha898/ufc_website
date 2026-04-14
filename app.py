import sqlite3
from pathlib import Path
from flask import Flask, render_template, request

app = Flask(__name__)
DB = Path("db/ufc.db")

def get_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

@app.route("/")
def index():
    con = get_db()
    fighters = con.execute("SELECT * FROM fighters LIMIT 8").fetchall()
    con.close()
    return render_template("index.html", fighters=fighters)

@app.route("/fighters")
def fighters():
    con = get_db()
    rows = con.execute("SELECT * FROM fighters").fetchall()
    con.close()
    return render_template("fighters.html", fighters=rows)

if __name__ == "__main__":
    app.run(debug=True)
