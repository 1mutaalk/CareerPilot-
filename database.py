"""SQLite persistence and local account management for CareerPilot."""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.getenv("CAREERPILOT_DB", "careerpilot.db")


def _connect():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    with _connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            profile_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            result_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            assessment_type TEXT NOT NULL,
            score REAL,
            total REAL,
            report TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_runs_user ON workflow_runs(user_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_assessments_user ON assessments(user_id, created_at);
        """)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _password_digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000).hex()


def create_user(email, display_name, password):
    email = email.strip().lower()
    display_name = display_name.strip()
    if "@" not in email or len(email) > 254:
        raise ValueError("Enter a valid email address.")
    if len(display_name) < 2:
        raise ValueError("Name must contain at least two characters.")
    if len(password) < 10:
        raise ValueError("Use a password with at least 10 characters.")
    salt = secrets.token_bytes(16)
    digest = _password_digest(password, salt)
    try:
        with _connect() as conn:
            cur = conn.execute(
                "INSERT INTO users(email, display_name, password_hash, password_salt, created_at) VALUES(?,?,?,?,?)",
                (email, display_name, digest, salt.hex(), _now()),
            )
            return {"id": cur.lastrowid, "email": email, "display_name": display_name}
    except sqlite3.IntegrityError as exc:
        raise ValueError("An account with this email already exists.") from exc


def authenticate(email, password):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    if not row:
        return None
    actual = _password_digest(password, bytes.fromhex(row["password_salt"]))
    if not hmac.compare_digest(actual, row["password_hash"]):
        return None
    return {"id": row["id"], "email": row["email"], "display_name": row["display_name"]}


def save_profile(user_id, profile_dict):
    with _connect() as conn:
        conn.execute("""INSERT INTO profiles(user_id, profile_json, updated_at) VALUES(?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET profile_json=excluded.profile_json, updated_at=excluded.updated_at""",
        (user_id, json.dumps(profile_dict, ensure_ascii=False), _now()))


def load_profile(user_id):
    with _connect() as conn:
        row = conn.execute("SELECT profile_json FROM profiles WHERE user_id=?", (user_id,)).fetchone()
    return json.loads(row["profile_json"]) if row else None


def save_workflow(user_id, result):
    with _connect() as conn:
        conn.execute("INSERT INTO workflow_runs(user_id, result_json, created_at) VALUES(?,?,?)",
                     (user_id, json.dumps(result, ensure_ascii=False), _now()))


def load_latest_workflow(user_id):
    with _connect() as conn:
        row = conn.execute("SELECT result_json FROM workflow_runs WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
    return json.loads(row["result_json"]) if row else None


def save_assessment(user_id, assessment_type, report, score=None, total=None):
    with _connect() as conn:
        conn.execute("INSERT INTO assessments(user_id, assessment_type, score, total, report, created_at) VALUES(?,?,?,?,?,?)",
                     (user_id, assessment_type, score, total, report, _now()))


def dashboard_stats(user_id):
    with _connect() as conn:
        runs = conn.execute("SELECT COUNT(*) AS n FROM workflow_runs WHERE user_id=?", (user_id,)).fetchone()["n"]
        assessments = conn.execute("SELECT COUNT(*) AS n FROM assessments WHERE user_id=?", (user_id,)).fetchone()["n"]
        latest = conn.execute("SELECT assessment_type, score, total, created_at FROM assessments WHERE user_id=? ORDER BY id DESC LIMIT 5", (user_id,)).fetchall()
    return {"runs": runs, "assessments": assessments, "recent": [dict(x) for x in latest]}


def logout_user():
    """No server-side session token is persisted; Streamlit session is cleared by UI."""
    return True
