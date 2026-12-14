import logging
import os
import psycopg2
from flask import Flask, jsonify, request

LOG_FILE = os.getenv("LOG_FILE", "/var/log/app/app.log")
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()],
)

app = Flask(__name__)

TABLE_SQL = "CREATE TABLE IF NOT EXISTS notes (id SERIAL PRIMARY KEY, text TEXT NOT NULL)"


@app.before_request
def log_request():
    logging.info("%s %s", request.method, request.path)


def run(sql, params=(), fetch=None):
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "notes"),
        user=os.getenv("DB_USER", "notes"),
        password=os.getenv("DB_PASSWORD", "notes"),
    )
    try:
        with conn, conn.cursor() as cur:
            cur.execute(TABLE_SQL)
            cur.execute(sql, params)
            if fetch == "one":
                return cur.fetchone()
            if fetch == "all":
                return cur.fetchall()
    finally:
        conn.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/notes")
def list_notes():
    rows = run("SELECT id, text FROM notes ORDER BY id", fetch="all")
    return jsonify([{"id": i, "text": t} for i, t in rows])


@app.post("/notes")
def add_note():
    data = request.get_json(silent=True) or {}
    text = data.get("text")
    if not text:
        return {"error": "field 'text' is required"}, 400
    note_id = run("INSERT INTO notes (text) VALUES (%s) RETURNING id", (text,), fetch="one")[0]
    return {"id": note_id, "text": text}, 201


@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    run("DELETE FROM notes WHERE id = %s", (note_id,))
    return "", 204


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
