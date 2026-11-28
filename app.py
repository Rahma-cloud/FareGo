import streamlit as st

from lib.auth import current_user, login_form
from lib.style import page_header, steps
from lib.wallet import get_balance, student_summary, driver_summary

st.set_page_config(page_title="FareGo", page_icon="🚌")

# A driver's QR code opens /Pay?driver=CODE. If the student is not signed in yet,
# remember the code (and that they want to pay) so it survives sign up / log in.
scanned = st.query_params.get("driver")
if scanned:
    st.session_state["driver_code"] = str(scanned)
    if current_user() is None:
        st.session_state["pending_pay"] = True


def landing():
    """The only page a visitor sees before signing in."""
    page_header("FareGo", "Cashless shuttle rides for students. Instant payments for drivers.")
    st.markdown("### What is FareGo?")
    st.write(
        "FareGo lets students pay their shuttle driver from their phone by scanning a QR code. "
        "No cash, and no waiting for bank transfers to be confirmed. Drivers see and hear every "
        "payment the moment it arrives, and everyone gets a record of every ride."
    )
    st.markdown("#### For students")
    steps([
        ("Sign up", "Create your free account"),
        ("Top up", "Add money to your wallet"),
        ("Scan and pay", "Scan the QR code, confirm with your PIN"),
        ("Get a receipt", "Every ride is recorded for you"),
    ])
    st.markdown("#### For drivers")
    steps([
        ("Sign up", "Register your bus"),
        ("Get your QR", "Print it and stick it on your bus"),
        ("Get paid", "See and hear each payment instantly"),
    ])
    st.divider()
    login_form()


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
            ("Top up", "Add money to your wallet"),
            ("Scan", "Scan the QR code on the shuttle"),
            ("Pay", "Confirm with your 4-digit PIN"),
            ("Done", "Your receipt is created for you"),
        ])
    else:
        st.caption("Driver account")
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
        st.session_state.pop("user", None)
        st.rerun()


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
            st.Page("pages/4_Wallet.py", title="Wallet", icon="💳", url_path="Wallet"),
            pay_page,
            st.Page("pages/2_Receipts.py", title="Receipts", icon="🧾", url_path="Receipts"),
            st.Page("pages/3_Insights.py", title="Insights", icon="📊", url_path="Insights"),
        ])
        # Came from a QR scan before signing in: go straight to paying.
        if st.session_state.pop("pending_pay", False):
            st.switch_page(pay_page)
    else:
        st.session_state.pop("pending_pay", None)
        nav = st.navigation([
            home_page,
            st.Page("pages/5_Driver.py", title="Driver dashboard", icon="🚌", url_path="Driver"),
            st.Page("pages/3_Insights.py", title="Income insights", icon="📊", url_path="Insights"),
        ])

nav.run()

