"""A small Flask + SQLite URL shortener."""
import os
import re
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urlparse

from flask import Flask, jsonify, redirect, render_template_string, request, url_for

app = Flask(__name__)
DB_PATH = os.environ.get("DATABASE_PATH", "shortlinks.db")
BASE_URL = os.environ.get("BASE_URL", "").rstrip("/")
CODE_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")

PAGE = """
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Link Shortener</title>
<style>
body{font:16px system-ui;background:#f3f6fb;margin:0;color:#172033}
main{max-width:720px;margin:8vh auto;padding:28px;background:white;border-radius:18px;box-shadow:0 12px 40px #1d355710}
h1{margin-top:0}input,button{font:inherit;padding:12px;border-radius:9px;border:1px solid #ccd4e0}
input{width:100%;box-sizing:border-box;margin:7px 0 14px}button{background:#2459d3;color:white;border:0;cursor:pointer}
small{color:#64748b}.result{margin-top:18px;padding:14px;background:#eef5ff;border-radius:10px;overflow-wrap:anywhere}
</style></head><body><main><h1>🔗 Link Shortener</h1>
<p>Turn a long URL into a compact shareable link.</p>
<form id="form"><label>Destination URL</label><input name="url" type="url" placeholder="https://example.com" required>
<label>Custom code (optional)</label><input name="code" placeholder="my-link" pattern="[A-Za-z0-9_-]{3,32}">
<button>Shorten URL</button></form><div id="result" class="result" hidden></div>
<small>Built with Flask and SQLite.</small></main>
<script>
document.querySelector('#form').addEventListener('submit',async e=>{
e.preventDefault();const data=Object.fromEntries(new FormData(e.target));
const box=document.querySelector('#result');box.hidden=false;box.textContent='Creating link…';
try{const r=await fetch('/api/shorten',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
const j=await r.json();if(!r.ok)throw new Error(j.error||'Request failed');
const a=document.createElement('a');a.href=j.short_url;a.textContent=j.short_url;a.target='_blank';box.replaceChildren(document.createTextNode('Your short link: '),a);
}catch(err){box.textContent=err.message;}
});
</script></body></html>
"""

def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS links(
            code TEXT PRIMARY KEY, url TEXT NOT NULL, clicks INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL, last_clicked TEXT)""")

def valid_url(value):
    try:
        parsed = urlparse(value)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except (TypeError, ValueError):
        return False

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.post("/api/shorten")
def shorten():
    payload = request.get_json(silent=True) or request.form
    destination = str(payload.get("url", "")).strip()
    code = str(payload.get("code", "")).strip()
    if not valid_url(destination):
        return jsonify(error="Enter a valid http:// or https:// URL."), 400
    if code and not CODE_RE.fullmatch(code):
        return jsonify(error="Custom code must be 3–32 letters, numbers, _ or -."), 400
    if not code:
        import secrets
        code = secrets.token_urlsafe(5).replace("-", "").replace("_", "")[:7]
    try:
        with connect() as db:
            db.execute("INSERT INTO links(code,url,created_at) VALUES(?,?,?)",
                       (code, destination, datetime.now(timezone.utc).isoformat()))
    except sqlite3.IntegrityError:
        return jsonify(error="That short code is already taken. Try another."), 409
    short_url = f"{BASE_URL}/{code}" if BASE_URL else url_for("follow", code=code, _external=True)
    return jsonify(code=code, short_url=short_url), 201

@app.get("/<code>")
def follow(code):
    with connect() as db:
        row = db.execute("SELECT url FROM links WHERE code=?", (code,)).fetchone()
        if row is None:
            return "Short link not found", 404
        db.execute("UPDATE links SET clicks=clicks+1,last_clicked=? WHERE code=?",
                   (datetime.now(timezone.utc).isoformat(), code))
    return redirect(row["url"], code=302)

@app.get("/api/stats/<code>")
def stats(code):
    with connect() as db:
        row = db.execute("SELECT code,url,clicks,created_at,last_clicked FROM links WHERE code=?",
                         (code,)).fetchone()
    if row is None:
        return jsonify(error="Short link not found."), 404
    return jsonify(dict(row))

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
