"""Keeps people signed in across page refreshes and new tabs.

How it works:
- After a login, the server creates a random token, stores only its hash in the
  `sessions` table, and the browser keeps the token (see lib/browser_store.py).
- When a new page session starts (a refresh, or a QR scan opening a new tab), the
  app asks the browser for the token, finds the matching row and signs the person in.
- Logging out deletes the row and clears the token from the browser.
"""
import hashlib
import secrets

import streamlit as st

from lib.db import execute, query

COOKIE_NAME = "farego_session"
DAYS = 30


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


@st.cache_resource(show_spinner=False)
def ensure_table():
    """Creates the sessions table if it is missing (once per app start)."""
    try:
        execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
              id INT AUTO_INCREMENT PRIMARY KEY,
              user_id INT NOT NULL,
              token_hash CHAR(64) NOT NULL UNIQUE,
              created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              expires_at DATETIME NOT NULL,
              FOREIGN KEY (user_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )
        execute("DELETE FROM sessions WHERE expires_at < NOW()")  # tidy up old ones, once per start
    except Exception:
        pass  # the table may already exist, or the database user may not be allowed to create it
    return True


def create_session(user_id):
    """Returns a new random token for this person (the browser keeps it)."""
    ensure_table()
    token = secrets.token_urlsafe(32)
    execute(
        f"INSERT INTO sessions (user_id, token_hash, expires_at) "
        f"VALUES (%s, %s, NOW() + INTERVAL {int(DAYS)} DAY)",
        (user_id, _hash(token)),
    )
    return token


def user_from_token(token):
    """The users row for a valid, unexpired token, or None."""
    if not token:
        return None
    ensure_table()
    rows = query(
        "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id "
        "WHERE s.token_hash = %s AND s.expires_at > NOW()",
        (_hash(token),),
    )
    return rows[0] if rows else None


def end_session(token):
    if token:
        execute("DELETE FROM sessions WHERE token_hash = %s", (_hash(token),))


def end_all_sessions(user_id):
    execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))