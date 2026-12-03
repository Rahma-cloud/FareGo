"""Login, PIN and session helpers (scan-to-pay, Person A).

Uses the existing users table from seed.py: email, password_hash, pin_hash
(both bcrypt) and role.
"""
import re
import secrets

import bcrypt
import streamlit as st

from lib import browser_store as store
from lib import session as sess
from lib.db import execute, get_conn, query
from lib.style import page_header
from lib.wallet import DEMO_CREDIT


# ---------- hashing (bcrypt, same as seed.py) ----------
def hash_secret(secret: str) -> str:
    return bcrypt.hashpw(secret.encode(), bcrypt.gensalt()).decode()


def verify_secret(secret: str, stored: str) -> bool:
    try:
        return bcrypt.checkpw(secret.encode(), stored.encode())
    except (ValueError, AttributeError, TypeError):
        return False


# ---------- users ----------
def display_name(row, fallback="User"):
    for key in ("full_name", "name", "username", "email"):
        if row.get(key):
            return str(row[key])
    return f"{fallback} {row.get('id', '')}".strip()


def user_name(user_id):
    rows = query("SELECT * FROM users WHERE id = %s", (user_id,))
    return display_name(rows[0]) if rows else "Unknown"


def _build_user(row):
    drv = query("SELECT id FROM drivers WHERE user_id = %s", (row["id"],))
    # Keep every column from the users table (id, full_name, email, role...)
    # so other pages can read them, but never keep the password or PIN hashes.
    user = {k: v for k, v in row.items() if k not in ("password_hash", "pin_hash")}
    user.update({
        "user_id": row["id"],
        "name": display_name(row),
        "role": row.get("role") or ("driver" if drv else "student"),
        "driver_id": drv[0]["id"] if drv else None,
    })
    return user


def authenticate(email, password):
    rows = query("SELECT * FROM users WHERE email = %s", (email,))
    if rows and verify_secret(password, rows[0]["password_hash"]):
        return _build_user(rows[0])
    return None


def verify_pin(user_id, pin):
    rows = query("SELECT pin_hash FROM users WHERE id = %s", (user_id,))
    return bool(rows) and verify_secret(pin, rows[0]["pin_hash"])


# ---------- sign up ----------
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_account(full_name, email, password, pin, role, bus_number=None):
    """Creates the user, their wallet (and a driver row for drivers) as one
    all-or-nothing step. Returns (user_id, None) or (None, error message)."""
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    if not full_name:
        return None, "Please enter your full name."
    if not _EMAIL_RE.match(email):
        return None, "Please enter a valid email address."
    if len(password or "") < 8:
        return None, "Password must be at least 8 characters."
    if not (len(pin or "") == 4 and pin.isdigit()):
        return None, "PIN must be exactly 4 digits."
    if role not in ("student", "driver"):
        return None, "Please choose student or driver."
    if role == "driver" and not (bus_number or "").strip():
        return None, "Please enter your bus number."
    # Keep within the column sizes in the database
    if len(full_name) > 100:
        return None, "Name is too long (100 characters at most)."
    if len(email) > 120:
        return None, "Email is too long (120 characters at most)."
    if role == "driver" and len(bus_number.strip()) > 20:
        return None, "Bus number is too long (20 characters at most)."

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cur.fetchall():
            return None, "An account with this email already exists. Please log in."
        cur.execute(
            "INSERT INTO users (full_name, email, password_hash, pin_hash, role) "
            "VALUES (%s, %s, %s, %s, %s)",
            (full_name, email, hash_secret(password), hash_secret(pin), role),
        )
        user_id = cur.lastrowid
        cur.execute(
            "INSERT INTO wallets (user_id, balance) VALUES (%s, %s)",
            (user_id, DEMO_CREDIT if role == "student" else 0),
        )
        if role == "driver":
            while True:  # random QR code value that is not used yet
                code = f"DRV-{secrets.token_hex(3).upper()}"
                cur.execute("SELECT id FROM drivers WHERE qr_code = %s", (code,))
                if not cur.fetchall():
                    break
            cur.execute(
                "INSERT INTO drivers (user_id, bus_number, qr_code) VALUES (%s, %s, %s)",
                (user_id, bus_number.strip(), code),
            )
        conn.commit()
        return user_id, None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------- forgot password ----------
def reset_password(email, pin, new_password):
    """Demo-level reset: the account's 4-digit PIN proves who you are.
    Returns (True, None) or (False, error message)."""
    email = (email or "").strip().lower()
    if len(new_password or "") < 8:
        return False, "New password must be at least 8 characters."
    rows = query("SELECT id, pin_hash FROM users WHERE email = %s", (email,))
    # Same message whether the email or the PIN is wrong, so nobody can use
    # this form to find out which emails are registered.
    if not rows or not verify_secret(pin or "", rows[0]["pin_hash"]):
        return False, "That email and PIN do not match."
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (hash_secret(new_password), rows[0]["id"]),
    )
    try:
        sess.end_all_sessions(rows[0]["id"])  # sign out everywhere after a reset
    except Exception:
        pass
    return True, None


_MAX_RESET_TRIES = 5


def forgot_form():
    st.caption("Forgot your password? Reset it with the 4-digit PIN you chose when you signed up.")
    with st.form("forgot_form"):
        email = st.text_input("Email", key="fp_email")
        pin = st.text_input("Your 4-digit PIN", type="password", max_chars=4, key="fp_pin")
        new_pw = st.text_input("New password (at least 8 characters)", type="password", key="fp_pw")
        confirm = st.text_input("Confirm new password", type="password", key="fp_pw2")
        submitted = st.form_submit_button("Reset password")
    if not submitted:
        return
    if st.session_state.get("reset_fails", 0) >= _MAX_RESET_TRIES:
        st.error("Too many wrong attempts. Please try again later.")
        return
    if new_pw != confirm:
        st.error("The two passwords do not match.")
        return
    ok, error = reset_password(email, pin, new_pw)
    if ok:
        st.session_state["reset_fails"] = 0
        st.success("Password updated. Open the Log in tab and sign in with your new password.")
    else:
        st.session_state["reset_fails"] = st.session_state.get("reset_fails", 0) + 1
        st.error(error)


# ---------- staying signed in ----------
def _sign_in(user):
    """Remember this person on the server and (via sync_storage) in their browser."""
    st.session_state["user"] = user
    st.session_state.pop("logged_out", None)
    try:
        st.session_state["session_token"] = sess.create_session(user["user_id"])
        st.session_state.pop("session_error", None)
    except Exception as exc:  # still signed in for this visit, just not remembered
        st.session_state.pop("session_token", None)
        st.session_state["session_error"] = repr(exc)


def logout():
    """Signs out on the server, clears the saved sign-in from the browser, and goes to the welcome page."""
    try:
        sess.end_session(st.session_state.get("session_token"))
    except Exception:
        pass
    for key in ("user", "session_token", "driver_code", "pending_pay", "scan_handled",
                "last_payment", "dup_pending", "baseline_tx", "announced_tx",
                "alert_audio", "sound_on"):
        st.session_state.pop(key, None)
    st.session_state["logged_out"] = True
    st.session_state["restore_checked"] = True  # do not sign back in automatically
    st.rerun()


def sync_storage():
    """Call once per run from app.py: keeps the browser's saved token in step with the login."""
    token = st.session_state.get("session_token")
    if st.session_state.get("user") and token:
        store.save_token(token)
    elif st.session_state.get("logged_out"):
        store.clear_token()


def restore_login():
    """Call first thing in app.py. A returning person is signed back in from the token
    saved in their browser. While the browser has not answered yet, a short loading
    screen is shown and the script stops (it runs again as soon as the browser replies)."""
    if st.session_state.get("user") or st.session_state.get("restore_checked"):
        return
    if st.query_params.get("nosave"):  # escape hatch if the browser never answers
        st.session_state["restore_checked"] = True
        del st.query_params["nosave"]
        return
    token = store.read_token()
    if token is None:
        page_header("FareGo", "Checking your saved sign-in...")
        params = {k: v for k, v in st.query_params.to_dict().items()}
        params["nosave"] = "1"
        from urllib.parse import urlencode
        st.markdown(
            f'<div class="fg-slow">Taking long? <a href="?{urlencode(params)}" target="_self">Tap here to continue</a></div>',
            unsafe_allow_html=True,
        )
        st.stop()
    st.session_state["restore_checked"] = True
    if not token:
        return
    try:
        row = sess.user_from_token(token)
    except Exception as exc:
        st.session_state["session_error"] = repr(exc)
        row = None
    if row:
        st.session_state["user"] = _build_user(row)
        st.session_state["session_token"] = token
    else:
        st.session_state["logged_out"] = True  # stale token: clear it from the browser


# ---------- Streamlit helpers ----------
def signup_form():
    # The role choice sits outside the form so the bus-number box can appear
    # as soon as "Driver" is picked.
    role = st.radio("I am a...", ["Student", "Driver"], horizontal=True, key="su_role").lower()
    with st.form("signup_form"):
        full_name = st.text_input("Full name", key="su_name")
        email = st.text_input("Email", key="su_email")
        password = st.text_input("Password (at least 8 characters)", type="password", key="su_pw")
        confirm = st.text_input("Confirm password", type="password", key="su_pw2")
        pin = st.text_input(
            "4-digit PIN (used to confirm payments)", type="password", max_chars=4, key="su_pin"
        )
        bus = st.text_input("Bus number (for example BUS-09)", key="su_bus") if role == "driver" else None
        submitted = st.form_submit_button("Create account")
    st.caption("Free to join. Pay your shuttle from your phone, no cash needed.")
    if submitted:
        if password != confirm:
            st.error("The two passwords do not match.")
            return
        user_id, error = create_account(full_name, email, password, pin, role, bus)
        if error:
            st.error(error)
            return
        _sign_in(authenticate(email.strip().lower(), password))
        st.rerun()


def login_form():
    st.markdown("#### Log in or create an account")
    tab_login, tab_signup, tab_forgot = st.tabs(["Log in", "Sign up", "Forgot password"])
    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_pw")
            submitted = st.form_submit_button("Log in")
        if submitted:
            user = authenticate(email.strip().lower(), password)
            if user:
                _sign_in(user)
                st.rerun()
            else:
                st.error("Wrong email or password.")
    with tab_signup:
        signup_form()
    with tab_forgot:
        forgot_form()


def _normalize(user):
    """The session may hold a user saved by another page (for example app.py)
    with only the users-table columns (id, full_name, role...). Rebuild it so
    it always has user_id, name, role and driver_id."""
    if all(k in user for k in ("user_id", "name", "role", "driver_id")):
        return user
    uid = user.get("user_id") or user.get("id")
    rows = query("SELECT * FROM users WHERE id = %s", (uid,)) if uid else []
    return _build_user(rows[0]) if rows else None


def current_user():
    """The logged-in user (normalised), or None. Shows nothing on screen."""
    user = st.session_state.get("user")
    if user:
        user = _normalize(user)
        st.session_state["user"] = user
    return user or None


def require_login(role=None):
    """Call at the top of any page. Returns the logged-in user as a dict:
    {"user_id", "name", "role" ("student" or "driver"), "driver_id"}."""
    user = current_user()
    if not user:
        login_form()
        st.stop()
    with st.sidebar:
        st.write(f"Signed in as **{user['name']}** ({user['role']})")
        if st.button("Log out"):
            logout()
    if role and user["role"] != role:
        st.error(f"This page is for {role}s. You are signed in as a {user['role']}.")
        st.stop()
    return user