import mysql.connector
import streamlit as st
from mysql.connector import pooling

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore

def _cfg():
    try:
        return dict(st.secrets["mysql"])
    except Exception:
        # Lets scripts such as seed.py run outside Streamlit (run them from the repo root)
        with open(".streamlit/secrets.toml", "rb") as f:
            return tomllib.load(f)["mysql"]


def _connect_args():
    c = _cfg()
    return dict(
        host=c["host"], port=c["port"], user=c["user"],
        password=c["password"], database=c["database"],
        time_zone="+01:00",   # Nigeria time (WAT)
    )
 
 
@st.cache_resource(show_spinner=False)
def _pool():
    """A few connections kept open and reused, so each query does not pay for a new
    login to the (far away) database."""
    return pooling.MySQLConnectionPool(
        pool_name="farego", pool_size=3, pool_reset_session=False, **_connect_args()
    )
 
 
def get_conn():
    try:
        return _pool().get_connection()   # reconnects by itself if the database dropped it
    except Exception:
        return mysql.connector.connect(**_connect_args())  # pool busy or unavailable
 
 
def _release(conn):
    """Ends any open transaction before the connection goes back to the pool."""
    try:
        conn.rollback()
    except Exception:
        pass
    conn.close()
 
 
def query(sql, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        return cur.fetchall()
    finally:
        _release(conn)
 
 
def execute(sql, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.lastrowid
    finally:
        _release(conn)


def get_fare():
    rows = query("SELECT setting_value FROM settings WHERE setting_key = 'fare'")
    return float(rows[0]["setting_value"])


def create_payment(student_id, driver_id, amount, flagged_duplicate=False):
    """Moves money, saves the transaction and its receipt row.
    Returns the transaction id, or None if the wallet balance is too low."""
    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT balance FROM wallets WHERE user_id = %s FOR UPDATE", (student_id,))
        row = cur.fetchone()
        if row is None or row["balance"] < amount:
            conn.rollback()
            return None
        cur.execute("UPDATE wallets SET balance = balance - %s WHERE user_id = %s", (amount, student_id))
        cur.execute(
            "UPDATE wallets w JOIN drivers d ON d.user_id = w.user_id "
            "SET w.balance = w.balance + %s WHERE d.id = %s",
            (amount, driver_id),
        )
        cur.execute(
            "INSERT INTO transactions (payer_user_id, payee_driver_id, amount, type, flagged_duplicate) "
            "VALUES (%s, %s, %s, 'fare', %s)",
            (student_id, driver_id, amount, 1 if flagged_duplicate else 0),
        )
        tx_id = cur.lastrowid
        cur.execute(
            "INSERT INTO receipts (transaction_id, receipt_no) VALUES (%s, %s)",
            (tx_id, f"FG-{tx_id:06d}"),
        )
        conn.commit()
        return tx_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
