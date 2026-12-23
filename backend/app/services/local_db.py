"""
ScamShield AI - Local SQLite Persistence & Authentication Service
Provides REAL user registration, salted scrypt password hashing, opaque server-side
session tokens, strict user_id data isolation, and persistent storage for profiles,
scans, saved reports, chat sessions/messages, and feedback when Supabase is not
configured. Zero external cloud account required!
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from app.core.config import BACKEND_DIR


DB_PATH = BACKEND_DIR / "data" / "scamshield_local.db"
SESSION_TTL_DAYS = 7


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_password(password: str, salt_hex: Optional[str] = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return digest.hex(), salt.hex()


def _verify_password(password: str, stored_hash: str, salt_hex: str) -> bool:
    computed, _ = _hash_password(password, salt_hex=salt_hex)
    return hmac.compare_digest(computed, stored_hash)


class LocalDatabaseService:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS profiles (
                    id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
                    full_name TEXT NOT NULL DEFAULT 'User',
                    avatar_url TEXT,
                    preferred_language TEXT NOT NULL DEFAULT 'auto',
                    age_range TEXT,
                    occupation_category TEXT,
                    theme TEXT NOT NULL DEFAULT 'dark',
                    store_raw_messages INTEGER NOT NULL DEFAULT 1,
                    email_notifications INTEGER NOT NULL DEFAULT 1,
                    safety_alerts INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS scans (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    scan_type TEXT NOT NULL,
                    message_text TEXT,
                    url TEXT,
                    raw_content_stored INTEGER NOT NULL DEFAULT 1,
                    detected_language TEXT NOT NULL DEFAULT 'unknown',
                    classification TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    model_confidence REAL,
                    scam_category TEXT NOT NULL DEFAULT 'None detected',
                    detected_tactics TEXT NOT NULL DEFAULT '[]',
                    indicators TEXT NOT NULL DEFAULT '[]',
                    explanation TEXT NOT NULL,
                    explanation_te TEXT,
                    recommended_action TEXT NOT NULL,
                    recommended_action_te TEXT,
                    model_version TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_local_scans_user ON scans (user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS saved_reports (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    scan_id TEXT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
                    report_title TEXT NOT NULL,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(user_id, scan_id)
                );

                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    title TEXT NOT NULL DEFAULT 'Cyber Safety Chat',
                    mode TEXT NOT NULL DEFAULT 'safety',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    response_type TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS feedback (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    scan_id TEXT REFERENCES scans(id) ON DELETE SET NULL,
                    feedback_type TEXT NOT NULL,
                    corrected_label TEXT,
                    comment TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )

    # ------------------------------------------------------------------
    # Authentication & Sessions
    # ------------------------------------------------------------------
    def _create_session(self, conn: sqlite3.Connection, user_id: str) -> str:
        token = f"local_{secrets.token_urlsafe(32)}"
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=SESSION_TTL_DAYS)
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now.isoformat(), expires.isoformat()),
        )
        return token

    def register_user(
        self,
        email: str,
        password: str,
        full_name: str,
        preferred_language: str = "auto",
        age_range: Optional[str] = None,
        occupation_category: Optional[str] = None,
    ) -> Dict[str, Any]:
        clean_email = email.strip().lower()
        clean_name = full_name.strip() or clean_email.split("@")[0]
        user_id = str(uuid.uuid4())
        now = _now_iso()
        pw_hash, pw_salt = _hash_password(password)

        with self._connect() as conn:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (clean_email,)).fetchone()
            if existing:
                raise ValueError("An account with this email already exists.")
            conn.execute(
                "INSERT INTO users (id, email, password_hash, password_salt, created_at) VALUES (?, ?, ?, ?, ?)",
                (user_id, clean_email, pw_hash, pw_salt, now),
            )
            conn.execute(
                """
                INSERT INTO profiles (
                    id, full_name, preferred_language, age_range, occupation_category,
                    theme, store_raw_messages, email_notifications, safety_alerts, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'dark', 1, 1, 1, ?, ?)
                """,
                (user_id, clean_name, preferred_language, age_range or None, occupation_category or None, now, now),
            )
            token = self._create_session(conn, user_id)

        profile = self.get_profile(user_id)
        return {
            "access_token": token,
            "user": {"id": user_id, "email": clean_email, "created_at": now},
            "profile": profile,
        }

    def login_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        clean_email = email.strip().lower()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, email, password_hash, password_salt, created_at FROM users WHERE email = ?",
                (clean_email,),
            ).fetchone()
            if not row or not _verify_password(password, row["password_hash"], row["password_salt"]):
                return None
            token = self._create_session(conn, row["id"])
            user_id = row["id"]
            created_at = row["created_at"]

        return {
            "access_token": token,
            "user": {"id": user_id, "email": clean_email, "created_at": created_at},
            "profile": self.get_profile(user_id),
        }

    def logout_token(self, token: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))

    def verify_token(self, token: Optional[str]) -> Optional[Dict[str, Any]]:
        if not token or not token.startswith("local_"):
            return None
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT u.id, u.email, u.created_at, s.expires_at
                FROM sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.token = ?
                """,
                (token,),
            ).fetchone()
            if not row:
                return None
            if datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                return None
            return {"id": row["id"], "email": row["email"], "created_at": row["created_at"]}

    def delete_user_account(self, user_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Profiles
    # ------------------------------------------------------------------
    def _row_to_profile(self, row: sqlite3.Row, email: Optional[str] = None) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "email": email,
            "full_name": row["full_name"],
            "avatar_url": row["avatar_url"],
            "preferred_language": row["preferred_language"],
            "age_range": row["age_range"],
            "occupation_category": row["occupation_category"],
            "theme": row["theme"],
            "store_raw_messages": bool(row["store_raw_messages"]),
            "email_notifications": bool(row["email_notifications"]),
            "safety_alerts": bool(row["safety_alerts"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT p.*, u.email FROM profiles p
                JOIN users u ON u.id = p.id
                WHERE p.id = ?
                """,
                (user_id,),
            ).fetchone()
            return self._row_to_profile(row, row["email"]) if row else None

    def update_profile(self, user_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {
            "full_name", "avatar_url", "preferred_language", "age_range",
            "occupation_category", "theme", "store_raw_messages",
            "email_notifications", "safety_alerts",
        }
        filtered = {k: v for k, v in updates.items() if k in allowed}
        if not filtered:
            return self.get_profile(user_id)
        for bool_key in ("store_raw_messages", "email_notifications", "safety_alerts"):
            if bool_key in filtered and filtered[bool_key] is not None:
                filtered[bool_key] = 1 if filtered[bool_key] else 0
        filtered["updated_at"] = _now_iso()
        cols = ", ".join(f"{k} = ?" for k in filtered.keys())
        vals = list(filtered.values()) + [user_id]
        with self._connect() as conn:
            conn.execute(f"UPDATE profiles SET {cols} WHERE id = ?", vals)
        return self.get_profile(user_id)

    # ------------------------------------------------------------------
    # Scans
    # ------------------------------------------------------------------
    def _row_to_scan(self, row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "scan_type": row["scan_type"],
            "message_text": row["message_text"],
            "url": row["url"],
            "raw_content_stored": bool(row["raw_content_stored"]),
            "detected_language": row["detected_language"],
            "classification": row["classification"],
            "risk_level": row["risk_level"],
            "risk_score": float(row["risk_score"]),
            "model_confidence": float(row["model_confidence"]) if row["model_confidence"] is not None else None,
            "scam_category": row["scam_category"],
            "detected_tactics": json.loads(row["detected_tactics"] or "[]"),
            "indicators": json.loads(row["indicators"] or "[]"),
            "explanation": row["explanation"],
            "explanation_te": row["explanation_te"],
            "recommended_action": row["recommended_action"],
            "recommended_action_te": row["recommended_action_te"],
            "model_version": row["model_version"],
            "metadata": json.loads(row["metadata"] or "{}"),
            "created_at": row["created_at"],
        }

    def insert_scan(self, record: Dict[str, Any]) -> Dict[str, Any]:
        scan_id = str(uuid.uuid4())
        now = _now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO scans (
                    id, user_id, scan_type, message_text, url, raw_content_stored,
                    detected_language, classification, risk_level, risk_score,
                    model_confidence, scam_category, detected_tactics, indicators,
                    explanation, explanation_te, recommended_action, recommended_action_te,
                    model_version, metadata, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    scan_id,
                    record["user_id"],
                    record["scan_type"],
                    record.get("message_text"),
                    record.get("url"),
                    1 if record.get("raw_content_stored", True) else 0,
                    record.get("detected_language", "unknown"),
                    record["classification"],
                    record["risk_level"],
                    float(record["risk_score"]),
                    record.get("model_confidence"),
                    record.get("scam_category", "None detected"),
                    json.dumps(record.get("detected_tactics", []), ensure_ascii=False),
                    json.dumps(record.get("indicators", []), ensure_ascii=False),
                    record["explanation"],
                    record.get("explanation_te"),
                    record["recommended_action"],
                    record.get("recommended_action_te"),
                    record.get("model_version", "unknown"),
                    json.dumps(record.get("metadata", {}), ensure_ascii=False),
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
            return self._row_to_scan(row)

    def list_scans(
        self,
        user_id: str,
        limit: int = 200,
        risk_level: Optional[str] = None,
        scan_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM scans WHERE user_id = ?"
        params: List[Any] = [user_id]
        if risk_level:
            query += " AND risk_level = ?"
            params.append(risk_level)
        if scan_type:
            query += " AND scan_type = ?"
            params.append(scan_type)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(min(max(limit, 1), 500))
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [self._row_to_scan(r) for r in rows]

    def get_scan(self, user_id: str, scan_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM scans WHERE id = ? AND user_id = ?",
                (scan_id, user_id),
            ).fetchone()
            return self._row_to_scan(row) if row else None

    def delete_scan(self, user_id: str, scan_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM scans WHERE id = ? AND user_id = ?", (scan_id, user_id))
            return cur.rowcount > 0

    def delete_all_scans(self, user_id: str) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM scans WHERE user_id = ?", (user_id,))
            return True

    # ------------------------------------------------------------------
    # Saved Reports
    # ------------------------------------------------------------------
    def save_report(self, user_id: str, scan_id: str, report_title: str, notes: Optional[str] = None) -> Optional[Dict[str, Any]]:
        rep_id = str(uuid.uuid4())
        now = _now_iso()
        with self._connect() as conn:
            owned = conn.execute("SELECT id FROM scans WHERE id = ? AND user_id = ?", (scan_id, user_id)).fetchone()
            if not owned:
                return None
            try:
                conn.execute(
                    "INSERT INTO saved_reports (id, user_id, scan_id, report_title, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (rep_id, user_id, scan_id, report_title, notes, now),
                )
            except sqlite3.IntegrityError:
                return None
            return {"id": rep_id, "user_id": user_id, "scan_id": scan_id, "report_title": report_title, "notes": notes, "created_at": now}

    def list_saved_reports(self, user_id: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM saved_reports WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                scan_row = conn.execute(
                    "SELECT * FROM scans WHERE id = ? AND user_id = ?",
                    (r["scan_id"], user_id),
                ).fetchone()
                out.append({
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "scan_id": r["scan_id"],
                    "report_title": r["report_title"],
                    "notes": r["notes"],
                    "created_at": r["created_at"],
                    "scans": self._row_to_scan(scan_row) if scan_row else None,
                })
            return out

    def delete_saved_report(self, user_id: str, report_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM saved_reports WHERE id = ? AND user_id = ?", (report_id, user_id))
            return cur.rowcount > 0

    # ------------------------------------------------------------------
    # Chat Sessions & Messages
    # ------------------------------------------------------------------
    def get_latest_chat(self, user_id: str) -> Dict[str, Any]:
        with self._connect() as conn:
            sess = conn.execute(
                "SELECT * FROM chat_sessions WHERE user_id = ? ORDER BY updated_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
            if not sess:
                return {"session_id": None, "messages": []}
            msgs = conn.execute(
                "SELECT id, role, content, response_type, created_at FROM chat_messages WHERE session_id = ? AND user_id = ? ORDER BY created_at ASC",
                (sess["id"], user_id),
            ).fetchall()
            return {
                "session_id": sess["id"],
                "messages": [dict(m) for m in msgs],
            }

    def save_chat_turn(
        self,
        user_id: str,
        user_message: str,
        assistant_message: str,
        response_type: str,
        mode: str = "safety",
        session_id: Optional[str] = None,
    ) -> str:
        now = _now_iso()
        with self._connect() as conn:
            sid = session_id
            if sid:
                owned = conn.execute(
                    "SELECT id FROM chat_sessions WHERE id = ? AND user_id = ?",
                    (sid, user_id),
                ).fetchone()
                if not owned:
                    sid = None
            if not sid:
                sid = str(uuid.uuid4())
                conn.execute(
                    "INSERT INTO chat_sessions (id, user_id, title, mode, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (sid, user_id, user_message[:60] or "Cyber Safety Chat", mode, now, now),
                )
            else:
                conn.execute(
                    "UPDATE chat_sessions SET updated_at = ? WHERE id = ? AND user_id = ?",
                    (now, sid, user_id),
                )
            conn.execute(
                "INSERT INTO chat_messages (id, session_id, user_id, role, content, response_type, created_at) VALUES (?, ?, ?, 'user', ?, NULL, ?)",
                (str(uuid.uuid4()), sid, user_id, user_message, now),
            )
            conn.execute(
                "INSERT INTO chat_messages (id, session_id, user_id, role, content, response_type, created_at) VALUES (?, ?, ?, 'assistant', ?, ?, ?)",
                (str(uuid.uuid4()), sid, user_id, assistant_message, response_type, now),
            )
            return sid

    def clear_chat(self, user_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM chat_sessions WHERE user_id = ?", (user_id,))

    # ------------------------------------------------------------------
    # Feedback
    # ------------------------------------------------------------------
    def insert_feedback(
        self,
        user_id: str,
        feedback_type: str,
        scan_id: Optional[str] = None,
        corrected_label: Optional[str] = None,
        comment: Optional[str] = None,
    ) -> Dict[str, Any]:
        fb_id = str(uuid.uuid4())
        now = _now_iso()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO feedback (id, user_id, scan_id, feedback_type, corrected_label, comment, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (fb_id, user_id, scan_id, feedback_type, corrected_label, comment, now),
            )
        return {"id": fb_id, "user_id": user_id, "feedback_type": feedback_type, "created_at": now}


local_db = LocalDatabaseService()
