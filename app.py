"""
app.py  –  UFC Fighter Rankings  |  Flask + SQLite
Run:  python app.py   →   http://127.0.0.1:5000
"""
import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, abort

app = Flask(__name__)
DB = Path("db/ufc.db")


# ── DB helper ────────────────────────────────────────────────────────────────
def get_db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


# ── HOME ─────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    con = get_db()
    champions = con.execute("""
        SELECT f.name, f.wins, f.losses, f.draws, f.nationality, d.name AS division
        FROM fighters f JOIN divisions d ON f.division_id = d.id
        WHERE f.rank = 'Champion' ORDER BY d.weight_limit DESC
    """).fetchall()
    recent = con.execute("""
        SELECT e.name AS event_name, e.event_date,
               f1.name AS f1, f2.name AS f2,
               w.name  AS winner, r.method
        FROM fight_results r
        JOIN events  e  ON r.event_id    = e.id
        JOIN fighters f1 ON r.fighter1_id = f1.id
        JOIN fighters f2 ON r.fighter2_id = f2.id
        LEFT JOIN fighters w  ON r.winner_id  = w.id
        ORDER BY e.event_date DESC LIMIT 5
    """).fetchall()
    stats = con.execute("""
        SELECT COUNT(*) AS total_fighters,
               SUM(wins) AS total_wins,
               COUNT(DISTINCT division_id) AS total_divisions
        FROM fighters
    """).fetchone()
    con.close()
    return render_template("index.html", champions=champions, recent=recent, stats=stats)


# ── FIGHTERS – READ (list) ────────────────────────────────────────────────────
@app.route("/fighters")
def fighters():
    division_id = request.args.get("division", type=int)
    search      = request.args.get("q", "").strip()
    con = get_db()

    query  = """SELECT f.*, d.name AS division_name
                FROM fighters f JOIN divisions d ON f.division_id = d.id WHERE 1=1"""
    params = []
    if division_id:
        query += " AND f.division_id = ?"; params.append(division_id)
    if search:
        query += " AND f.name LIKE ?";     params.append(f"%{search}%")
    query += " ORDER BY d.weight_limit DESC, CASE f.rank WHEN 'Champion' THEN 0 ELSE CAST(REPLACE(f.rank,'#','') AS INTEGER) END"

    rows = con.execute(query, params).fetchall()
    divs = con.execute("SELECT * FROM divisions ORDER BY weight_limit DESC").fetchall()
    con.close()
    return render_template("fighters.html", fighters=rows, divisions=divs,
                           active_div=division_id, search=search)


# ── FIGHTERS – READ (single) ──────────────────────────────────────────────────
@app.route("/fighters/<int:fid>")
def fighter_detail(fid):
    con = get_db()
    f = con.execute("""SELECT f.*, d.name AS division_name, d.weight_limit
                       FROM fighters f JOIN divisions d ON f.division_id = d.id
                       WHERE f.id = ?""", (fid,)).fetchone()
    if not f: abort(404)
    fights = con.execute("""
        SELECT e.name AS event_name, e.event_date,
               f1.name AS opponent,
               CASE WHEN r.winner_id = ? THEN 'WIN'
                    WHEN r.winner_id IS NULL THEN 'DRAW'
                    ELSE 'LOSS' END AS result,
               r.method, r.round, r.time
        FROM fight_results r
        JOIN events   e  ON r.event_id = e.id
        JOIN fighters f1 ON (CASE WHEN r.fighter1_id = ? THEN r.fighter2_id ELSE r.fighter1_id END) = f1.id
        WHERE r.fighter1_id = ? OR r.fighter2_id = ?
        ORDER BY e.event_date DESC
    """, (fid, fid, fid, fid)).fetchall()
    con.close()
    return render_template("fighter_detail.html", fighter=f, fights=fights)


# ── FIGHTERS – CREATE ─────────────────────────────────────────────────────────
@app.route("/fighters/new", methods=["GET", "POST"])
def fighter_new():
    con = get_db()
    divs = con.execute("SELECT * FROM divisions ORDER BY weight_limit DESC").fetchall()
    if request.method == "POST":
        name   = request.form["name"].strip()
        div_id = request.form["division_id"]
        rank   = request.form["rank"].strip() or "#NR"
        wins   = int(request.form.get("wins",   0) or 0)
        losses = int(request.form.get("losses", 0) or 0)
        draws  = int(request.form.get("draws",  0) or 0)
        nat    = request.form.get("nationality", "").strip()
        age    = request.form.get("age", None)
        age    = int(age) if age else None
        if not name:
            con.close()
            return render_template("fighter_form.html", divisions=divs, fighter=None)
        con.execute(
            "INSERT INTO fighters (name,division_id,rank,wins,losses,draws,nationality,age) VALUES (?,?,?,?,?,?,?,?)",
            (name, div_id, rank, wins, losses, draws, nat, age)
        )
        con.commit(); con.close()
        return redirect(url_for("fighters"))
    con.close()
    return render_template("fighter_form.html", divisions=divs, fighter=None)


# ── FIGHTERS – UPDATE ─────────────────────────────────────────────────────────
@app.route("/fighters/<int:fid>/edit", methods=["GET", "POST"])
def fighter_edit(fid):
    con = get_db()
    f    = con.execute("SELECT * FROM fighters WHERE id = ?", (fid,)).fetchone()
    divs = con.execute("SELECT * FROM divisions ORDER BY weight_limit DESC").fetchall()
    if not f: abort(404)
    if request.method == "POST":
        name   = request.form["name"].strip()
        div_id = request.form["division_id"]
        rank   = request.form["rank"].strip() or "#NR"
        wins   = int(request.form.get("wins",   0) or 0)
        losses = int(request.form.get("losses", 0) or 0)
        draws  = int(request.form.get("draws",  0) or 0)
        nat    = request.form.get("nationality", "").strip()
        age    = request.form.get("age", None)
        age    = int(age) if age else None
        if not name:
            return render_template("fighter_form.html", divisions=divs, fighter=f)
        con.execute(
            "UPDATE fighters SET name=?,division_id=?,rank=?,wins=?,losses=?,draws=?,nationality=?,age=? WHERE id=?",
            (name, div_id, rank, wins, losses, draws, nat, age, fid)
        )
        con.commit(); con.close()
        return redirect(url_for("fighter_detail", fid=fid))
    con.close()
    return render_template("fighter_form.html", divisions=divs, fighter=f)


# ── FIGHTERS – DELETE ─────────────────────────────────────────────────────────
@app.route("/fighters/<int:fid>/delete", methods=["POST"])
def fighter_delete(fid):
    con = get_db()
    f = con.execute("SELECT name FROM fighters WHERE id = ?", (fid,)).fetchone()
    if not f: abort(404)
    con.execute("DELETE FROM fight_results WHERE fighter1_id=? OR fighter2_id=?", (fid, fid))
    con.execute("DELETE FROM fighters WHERE id = ?", (fid,))
    con.commit(); con.close()
    return redirect(url_for("fighters"))


# ── EVENTS ───────────────────────────────────────────────────────────────────
@app.route("/events")
def events():
    con = get_db()
    evts = con.execute("""
        SELECT e.*, COUNT(r.id) AS fight_count
        FROM events e LEFT JOIN fight_results r ON r.event_id = e.id
        GROUP BY e.id ORDER BY e.event_date DESC
    """).fetchall()
    con.close()
    return render_template("events.html", events=evts)


@app.route("/events/<int:eid>")
def event_detail(eid):
    con = get_db()
    ev = con.execute("SELECT * FROM events WHERE id = ?", (eid,)).fetchone()
    if not ev: abort(404)
    fights = con.execute("""
        SELECT f1.name AS fighter1, f2.name AS fighter2,
               w.name  AS winner,  r.method, r.round, r.time
        FROM fight_results r
        JOIN fighters f1 ON r.fighter1_id = f1.id
        JOIN fighters f2 ON r.fighter2_id = f2.id
        LEFT JOIN fighters w ON r.winner_id = w.id
        WHERE r.event_id = ?
    """, (eid,)).fetchall()
    con.close()
    return render_template("event_detail.html", event=ev, fights=fights)


# ── DIVISIONS ─────────────────────────────────────────────────────────────────
@app.route("/divisions")
def divisions():
    con = get_db()
    divs = con.execute("""
        SELECT d.*, COUNT(f.id) AS fighter_count,
               (SELECT f2.name FROM fighters f2
                WHERE f2.division_id = d.id AND f2.rank='Champion' LIMIT 1) AS champion
        FROM divisions d LEFT JOIN fighters f ON f.division_id = d.id
        GROUP BY d.id ORDER BY d.weight_limit DESC
    """).fetchall()
    con.close()
    return render_template("divisions.html", divisions=divs)


# ── 404 ───────────────────────────────────────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    if not DB.exists():
        print("⚠️  DB not found – place ufc.db in the db/ folder")
    app.run(debug=True)
