import time

import streamlit as st

from lib.auth import current_user, login_form, logout, restore_login, sync_storage, user_name
from lib.db import get_fare, query
from lib.style import page_header, steps
from lib.wallet import get_balance, student_summary, driver_summary

st.set_page_config(page_title="FareGo", page_icon="🚌")

# Signs a returning person back in from the sign-in saved in their browser.
restore_login()
user = current_user()

# A driver's QR code opens https://.../?driver=CODE. Keep the code, then remove it from
# the address so a refresh does not "scan" the same driver again.
scanned = st.query_params.get("driver")
if scanned:
    scanned = str(scanned)
    st.query_params.clear()
    if scanned == st.session_state.get("scan_handled"):
        scanned = None  # the same scan again (the address was slow to clear): ignore it
    else:
        st.session_state["driver_code"] = scanned
        if user is None:
            st.session_state["pending_pay"] = True  # pay as soon as they have logged in

# Keeps the browser's saved sign-in in step with the login (saves or clears it).
sync_storage()


def scan_card():
    """Shown to someone who opened a bus QR link before signing in."""
    code = st.session_state.get("driver_code")
    if not (code and st.session_state.get("pending_pay")):
        return
    rows = query("SELECT user_id, bus_number FROM drivers WHERE qr_code = %s", (code,))
    if not rows:
        st.warning("This QR code is not linked to a driver. Please scan the sticker again.")
        return
    try:
        fare = f" Fare: ₦{get_fare():,.0f}."
    except Exception:
        fare = ""
    st.info(
        f"You are about to pay **{user_name(rows[0]['user_id'])}** (Bus {rows[0]['bus_number']}).{fare} "
        "Log in to continue, and you will go straight to payment."
    )


def about():
    st.markdown("### What is FareGo?")
    st.write(
        "FareGo lets students pay their shuttle driver from their phone by scanning a QR code. "
        "No cash, and no waiting for bank transfers to be confirmed. Drivers see and hear every "
        "payment the moment it arrives, and everyone gets a record of every ride."
    )
    st.markdown("#### For students")
    steps([
        ("Sign up", "Create your free account"),
        ("Get credit", "Your wallet holds your ride money"),
        ("Scan and pay", "Scan the QR code, confirm with your PIN"),
        ("Get a receipt", "Every ride is recorded for you"),
    ])
    st.markdown("#### For drivers")
    steps([
        ("Sign up", "Register your bus"),
        ("Get your QR", "Print it and stick it on your bus"),
        ("Get paid", "See and hear each payment instantly"),
    ])


def debug_panel():
    """Team only: open the site with ?debug=1 to see why a sign-in was or was not saved."""
    if not st.query_params.get("debug"):
        return
    started = time.perf_counter()
    try:
        query("SELECT 1")
        db_ms = round((time.perf_counter() - started) * 1000)
    except Exception as exc:
        db_ms = repr(exc)
    with st.expander("Debug (team only)"):
        st.write({
            "database_round_trip_ms": db_ms,
            "streamlit_version": st.__version__,
            "signed_in": bool(st.session_state.get("user")),
            "restore_checked": st.session_state.get("restore_checked"),
            "session_token_set": bool(st.session_state.get("session_token")),
            "session_error": st.session_state.get("session_error"),
            "logged_out_flag": st.session_state.get("logged_out"),
        })


def landing():
    """The only page a visitor sees before signing in."""
    if st.session_state.get("pending_pay") and st.session_state.get("driver_code"):
        # Came from a bus QR code: log in first, the long story can wait.
        page_header("FareGo", "Log in to pay your driver.")
        scan_card()
        login_form()
        with st.expander("New to FareGo? See what it is about"):
            about()
    else:
        page_header("FareGo", "Cashless shuttle rides for students. Instant payments for drivers.")
        about()
        st.divider()
        login_form()
    debug_panel()


def home():
    user = current_user()
    page_header("FareGo", "Pay your shuttle in seconds.")
    st.subheader(f"Welcome, {user['name']}")

    if user["role"] == "student":
        st.caption("Student account")
        s = student_summary(user["user_id"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Wallet balance", f"₦{get_balance(user['user_id']):,.0f}")
        c2.metric("Rides this week", s["rides"])
        c3.metric("Spent this week", f"₦{s['spent']:,.0f}")

        st.markdown("#### How it works")
        steps([
            ("Scan", "Scan the QR code on the shuttle"),
            ("Pay", "Confirm with your 4-digit PIN"),
            ("Show", "Show the green screen to the driver"),
            ("Done", "Your receipt is created for you"),
        ])
    else:
        st.caption("Driver account")
        if st.session_state.pop("driver_note", False):
            st.info(
                "This is the link behind your QR sticker. When a student scans the sticker, "
                "they land here, sign in, and pay you. You will see and hear it on your dashboard."
            )
        d = driver_summary(user["driver_id"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Wallet balance", f"₦{get_balance(user['user_id']):,.0f}")
        c2.metric("Payments today", d["payments"])
        c3.metric("Earned today", f"₦{d['earned']:,.0f}")

        st.markdown("#### How it works")
        steps([
            ("Show your QR", "Stick it on your bus"),
            ("Student scans", "They pay with their PIN"),
            ("You see it", "Payment shows on your dashboard"),
        ])

    if st.button("Log out"):
        logout()
    debug_panel()


# The menu is built from who is signed in: visitors get one page, nothing else.
user = current_user()
if user is None:
    nav = st.navigation([st.Page(landing, title="Welcome", icon="🚌", default=True)])
else:
    home_page = st.Page(home, title="Home", icon="🏠", default=True)
    if user["role"] == "student":
        pay_page = st.Page("pages/1_Pay.py", title="Pay", icon="🚌", url_path="Pay")
        nav = st.navigation([
            home_page,
            pay_page,
            st.Page("pages/4_Wallet.py", title="Wallet", icon="💳", url_path="Wallet"),
            st.Page("pages/2_Receipts.py", title="Receipts", icon="🧾", url_path="Receipts"),
            st.Page("pages/3_Insights.py", title="Insights", icon="📊", url_path="Insights"),
            st.Page("pages/6_Chat.py", title="Ask FareGo", icon="💬", url_path="Chat"),
        ])
        # Came from a QR scan: go straight to paying, once per scan.
        if scanned or st.session_state.pop("pending_pay", False):
            st.session_state["scan_handled"] = st.session_state.get("driver_code")
            try:
                st.switch_page(pay_page, query_params={})
            except TypeError:  # older Streamlit without the query_params option
                st.switch_page(pay_page)
    else:
        st.session_state.pop("pending_pay", None)
        if scanned:
            st.session_state["driver_note"] = True
        nav = st.navigation([
            home_page,
            st.Page("pages/5_Driver.py", title="Driver dashboard", icon="🚌", url_path="Driver"),
            st.Page("pages/3_Insights.py", title="Income insights", icon="📊", url_path="Insights"),
            st.Page("pages/6_Chat.py", title="Ask FareGo", icon="💬", url_path="Chat"),
        ])

nav.run()