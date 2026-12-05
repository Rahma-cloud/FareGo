"""Student: pay the shuttle driver whose QR code was scanned."""
from datetime import datetime, timedelta, timezone

import streamlit as st

from lib.auth import require_login, verify_pin
from lib.db import create_payment
from lib.sound import announce_audio, payment_sent_message
from lib.style import page_header, pay_summary, payment_card
from lib.wallet import cached_fare, driver_info, get_balance

# Person C's duplicate check. Open lib/detection.py and make sure the function
# name and the arguments below match it. Until then it never flags anything.
try:
    from lib.detection import check_duplicate
except ImportError:
    def check_duplicate(student_id, driver_id, amount):
        return False

page_header("Pay your shuttle driver", "Scan, confirm with your PIN and ride.", "🚌")

# 1. Must be logged in as a student (app.py already took care of any scanned QR code)
user = require_login("student")

# 2. After paying: a big confirmation the student can show the driver
last = st.session_state.get("last_payment")
if last:
    payment_card(last["amount"], last["driver"], last["bus"], last["time"], last["receipt"], last["balance"])
    if last.get("flagged"):
        st.caption("This payment was marked as a possible duplicate.")
    if last.get("play"):  # say it out loud once, so the driver hears it too
        last["play"] = False
        data, fmt = announce_audio(payment_sent_message(last["amount"], last["driver"]))
        st.audio(data, format=fmt, autoplay=True)
    if st.button("Done", type="primary"):
        st.session_state.pop("last_payment", None)
        st.rerun()
    st.stop()

# 3. Which driver?
driver_code = st.session_state.get("driver_code")
if not driver_code:
    st.info("Scan the QR code on the shuttle with your phone camera to pay.")
    st.stop()

info = driver_info(driver_code)
if not info:
    st.error("This QR code is not linked to a driver.")
    st.stop()
driver_id = info["id"]
driver_plain = info["full_name"]
bus_number = info["bus_number"]

fare = cached_fare()
balance = get_balance(user["user_id"])

pay_summary(driver_plain, bus_number, fare)
st.caption(f"Your balance: ₦{balance:,.0f}")

# Problem message from the last attempt (shown after the page reloads)
result = st.session_state.pop("pay_result", None)
if result:
    st.error(result)

if balance < fare:
    st.warning("Your balance is too low for this ride.")
    st.page_link("pages/4_Wallet.py", label="Top up your wallet")
    st.stop()


def finish_payment(flagged):
    tx_id = create_payment(user["user_id"], driver_id, fare, flagged_duplicate=flagged)
    st.session_state["dup_pending"] = False
    if tx_id is None:
        st.session_state["pay_result"] = "Payment failed: balance too low."
    else:
        st.session_state.pop("driver_code", None)  # next time, start again from "scan"
        wat = timezone(timedelta(hours=1))  # Nigeria time, no clock changes
        st.session_state["last_payment"] = {
            "amount": fare,
            "driver": driver_plain,
            "bus": bus_number,
            "time": datetime.now(wat).strftime("%d %b %Y, %I:%M %p"),
            "receipt": f"FG-{tx_id:06d}",
            "balance": balance - fare,
            "flagged": flagged,
            "play": True,
        }
    st.rerun()


with st.form("pay_form", clear_on_submit=True):
    pin = st.text_input("Enter your 4-digit PIN", type="password", max_chars=4)
    submitted = st.form_submit_button(f"Pay ₦{fare:,.0f}", type="primary")

if submitted:
    st.session_state["dup_pending"] = False
    with st.spinner("Sending your payment..."):
        if not verify_pin(user["user_id"], pin):
            st.error("Wrong PIN. Try again.")
        elif check_duplicate(user["user_id"], driver_id, fare):
            st.session_state["dup_pending"] = True
        else:
            finish_payment(False)

# Duplicate rule from the PRD: warn only, the student can still continue
if st.session_state.get("dup_pending"):
    st.warning(
        "You just paid this driver the same amount. "
        "Pay again, for example if you are paying for a friend?"
    )
    yes_col, no_col = st.columns(2)
    if yes_col.button("Yes, pay again"):
        with st.spinner("Sending your payment..."):
            finish_payment(True)
    if no_col.button("Cancel"):
        st.session_state["dup_pending"] = False
        st.rerun()