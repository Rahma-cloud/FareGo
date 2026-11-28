"""Driver: live payment confirmation with voice alert, earnings, QR sticker, history."""
import streamlit as st

from lib.auth import require_login, user_name
from lib.db import query
from lib.qr import driver_link, qr_png_bytes
from lib.sound import announce_audio, payment_message
from lib.style import date_config, page_header
from lib.wallet import get_balance, driver_summary, driver_history_table

page_header("Driver dashboard", "See and hear payments the moment they arrive.")

user = require_login("driver")
driver_id = user["driver_id"]

# Only payments that arrive AFTER this page opens count as new
if "baseline_tx" not in st.session_state:
    last = query(
        "SELECT COALESCE(MAX(id), 0) AS last_id FROM transactions "
        "WHERE payee_driver_id = %s",
        (driver_id,),
    )
    st.session_state["baseline_tx"] = last[0]["last_id"]
    st.session_state["announced_tx"] = last[0]["last_id"]

# Sound controls. Phones only allow sound after the driver taps something on
# the page, so the driver turns this on once when they open the dashboard.
sound_col, test_col = st.columns([2, 1])
sound_col.toggle("Sound alerts: say each payment out loud", key="sound_on")
if test_col.button("Test sound"):
    data, fmt = announce_audio(payment_message(200, "Adeola"))
    st.audio(data, format=fmt, autoplay=True)
st.caption("Keep this page open with your screen on to hear payments.")


@st.fragment(run_every=3)
def live_panel():
    d = driver_summary(driver_id)
    c1, c2, c3 = st.columns(3)
    c1.metric("Wallet balance", f"₦{get_balance(user['user_id']):,.0f}")
    c2.metric("Payments today", d["payments"])
    c3.metric("Earned today", f"₦{d['earned']:,.0f}")

    sound_on = st.session_state.get("sound_on", False)
    if not sound_on:
        st.session_state["alert_audio"] = None

    newest = query(
        "SELECT * FROM transactions WHERE payee_driver_id = %s AND id > %s "
        "ORDER BY id DESC LIMIT 1",
        (driver_id, st.session_state["baseline_tx"]),
    )
    if newest:
        t = newest[0]
        who = user_name(t["payer_user_id"])
        st.success(f"PAYMENT RECEIVED: ₦{float(t['amount']):,.0f} from {who}")
        if t["id"] > st.session_state["announced_tx"]:
            st.session_state["announced_tx"] = t["id"]
            if sound_on:
                st.session_state["alert_audio"] = announce_audio(payment_message(t["amount"], who))
        alert = st.session_state.get("alert_audio")
        if sound_on and alert:
            st.audio(alert[0], format=alert[1], autoplay=True)
    else:
        st.info("Waiting for payments...")

    st.markdown("#### Recent payments")
    rows = driver_history_table(driver_id)
    if rows:
        st.dataframe(rows, hide_index=True, column_config=date_config())
    else:
        st.write("No payments yet.")


live_panel()

st.markdown("#### Your QR sticker")
bus = query("SELECT bus_number, qr_code FROM drivers WHERE id = %s", (driver_id,))[0]
link = driver_link(bus["qr_code"])
png = qr_png_bytes(link)

left, right = st.columns([1, 1.4])
with left:
    st.image(png, width=240)
    st.download_button(
        "Download QR sticker", data=png, file_name=f"driver_{driver_id}.png", mime="image/png"
    )
with right:
    st.write(f"**Bus {bus['bus_number']}**")
    st.write(
        "Print this code and stick it on your bus. Students scan it with their "
        "phone camera, confirm with their PIN, and the payment appears above."
    )
    st.caption(link)